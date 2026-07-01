"""
VideoCheck Pro - 压缩分析模块
"""
import numpy as np
import cv2
from pathlib import Path
from .base import Analyzer, AnalysisResult, RiskLevel

class CompressionAnalyzer(Analyzer):
    """分析视频压缩特征，检测双重压缩、量化异常等"""

    @property
    def name(self) -> str:
        return "压缩分析"

    def analyze(self) -> AnalysisResult:
        result = self.result
        result.weight = 0.15
        import subprocess, re, json as json_mod
        from ..utils.ffmpeg_helper import FFmpegHelper
        ff = FFmpegHelper()
        info = ff.get_video_info(self.video_path_str)
        streams = info.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"), {})

        # 读取量化参数
        qp_values = []
        try:
            cmd = [
                ff.ffprobe_path, "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "frame=qp",
                "-of", "csv=p=0",
                self.video_path_str
            ]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            for line in r.stdout.strip().split("\n"):
                line = line.strip()
                if line and line != "N/A":
                    try:
                        qp_values.append(float(line))
                    except ValueError:
                        pass
        except Exception:
            pass

        # DCT 频域分析（采样帧）
        cap = cv2.VideoCapture(self.video_path_str)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        freq_anomalies = 0
        dct_samples = []
        sample_step = max(1, total // 100) if total > 100 else 1

        for i in range(0, total, sample_step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.resize(gray, (256, 256))
            dct = cv2.dct(np.float32(gray))
            dct_energy = np.sum(np.abs(dct)) / (256 * 256)
            dct_samples.append(float(dct_energy))
        cap.release()

        if dct_samples:
            dct_mean = np.mean(dct_samples)
            dct_std = np.std(dct_samples)
            for v in dct_samples:
                if abs(v - dct_mean) > 3 * dct_std:
                    freq_anomalies += 1
        else:
            dct_mean = 0
            dct_std = 0

        # 生成 QP 分布图
        heatmap_path = None
        if qp_values:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, axes = plt.subplots(1, 2, figsize=(12, 4))
            axes[0].plot(qp_values[:500], "b-", alpha=0.6)
            axes[0].set_xlabel("帧序号")
            axes[0].set_ylabel("QP 值")
            axes[0].set_title("QP 分布（前500帧）")
            axes[0].grid(True, alpha=0.3)
            axes[1].hist(qp_values, bins=30, color="steelblue", alpha=0.7, edgecolor="white")
            axes[1].set_xlabel("QP 值")
            axes[1].set_ylabel("频次")
            axes[1].set_title("QP 直方图")
            plt.tight_layout()
            heatmap_path = str(self.output_dir / "heatmap" / "qp_distribution.png")
            plt.savefig(heatmap_path, dpi=150, bbox_inches="tight")
            plt.close()

        qp_stats = {}
        if qp_values:
            qp_stats = {
                "min": min(qp_values), "max": max(qp_values),
                "avg": round(float(np.mean(qp_values)), 2),
                "std": round(float(np.std(qp_values)), 2),
                "samples": len(qp_values),
            }

        result.details = {
            "qp_stats": qp_stats,
            "dct_analysis": {
                "mean_energy": round(float(dct_mean), 4) if dct_samples else 0,
                "std_energy": round(float(dct_std), 4) if dct_samples else 0,
                "freq_anomalies": freq_anomalies,
                "samples_count": len(dct_samples),
            },
            "has_qp_info": len(qp_values) > 0,
            "heatmap_path": heatmap_path,
            "codec_info": {
                "codec": video.get("codec_name", "未知"),
                "profile": video.get("profile", "未知"),
            }
        }

        score = 100.0
        if qp_values:
            qp_std = float(np.std(qp_values))
            if qp_std > 10:
                score -= 15
                self._add_anomaly(f"QP 分布异常 (标准差 {qp_std:.2f})，提示双重压缩", "high")
        if freq_anomalies > len(dct_samples) * 0.1:
            score -= 10
            self._add_anomaly("频域异常帧比例偏高，可能存在压缩痕迹", "warning")

        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            f"压缩分析完成，QP 样本: {len(qp_values)}",
            qp_stats,
            viz_path=heatmap_path
        ))
        return result
