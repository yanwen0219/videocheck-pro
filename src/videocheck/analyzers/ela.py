"""
VideoCheck Pro - ELA (Error Level Analysis) 分析模块
"""
import numpy as np
import cv2
from pathlib import Path
from .base import Analyzer, AnalysisResult, RiskLevel

class ELAAnalyzer(Analyzer):
    """视频版 ELA 分析：对每帧重新压缩并对比差异"""

    @property
    def name(self) -> str:
        return "ELA 分析"

    def analyze(self) -> AnalysisResult:
        result = self.result
        result.weight = 0.10
        cap = cv2.VideoCapture(self.video_path_str)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        errors = []
        error_frames = []
        heatmap_dir = Path(self.output_dir / "heatmap")
        heatmap_dir.mkdir(parents=True, exist_ok=True)
        sample_step = max(1, total // 200) if total > 200 else 1
        checked = 0

        for i in range(0, total, sample_step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                continue
            checked += 1
            h, w = frame.shape[:2]
            scale = min(640 / w, 360 / h, 1.0)
            if scale < 1.0:
                frame = cv2.resize(frame, None, fx=scale, fy=scale)
            encode_params = [cv2.IMWRITE_JPEG_QUALITY, 85]
            _, enc = cv2.imencode(".jpg", frame, encode_params)
            dec = cv2.imdecode(enc, cv2.IMREAD_COLOR)
            diff = cv2.absdiff(frame, dec)
            gray_diff = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
            mean_err = float(np.mean(gray_diff))
            errors.append(mean_err)
            if mean_err > 15:
                error_frames.append(i)

        cap.release()

        # 生成热力图样本
        heatmap_path = None
        if errors:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6))
            ax1.plot(range(len(errors)), errors, "b-", alpha=0.7)
            ax1.set_xlabel("采样帧序号")
            ax1.set_ylabel("平均 ELA 误差")
            ax1.set_title("ELA 误差分布")
            ax1.grid(True, alpha=0.3)
            if error_frames:
                sample_idx = [i // sample_step for i in error_frames if i // sample_step < len(errors)]
                ax1.scatter(sample_idx, [errors[i] for i in sample_idx if i < len(errors)],
                           c="red", s=30, label="异常帧")
                ax1.legend()
            ax2.hist(errors, bins=50, color="steelblue", alpha=0.7)
            ax2.set_xlabel("ELA 误差值")
            ax2.set_ylabel("频次")
            ax2.set_title("ELA 误差直方图")
            plt.tight_layout()
            heatmap_path = str(heatmap_dir / "ela_analysis.png")
            plt.savefig(heatmap_path, dpi=150, bbox_inches="tight")
            plt.close()

        avg_err = float(np.mean(errors)) if errors else 0
        max_err_val = float(np.max(errors)) if errors else 0

        result.details = {
            "frames_analyzed": checked,
            "sample_rate": sample_step,
            "avg_error": round(avg_err, 4),
            "max_error": round(max_err_val, 4),
            "error_frames_count": len(error_frames),
            "error_frames_indices": error_frames[:50],
            "heatmap_path": heatmap_path,
        }

        score = 100.0
        if avg_err > 10:
            score -= 20
            self._add_anomaly(f"ELA 平均误差偏高 ({avg_err:.2f})，可能存在篡改", "high")
        if len(error_frames) > checked * 0.05:
            score -= 15
            self._add_anomaly(f"检测到 {len(error_frames)} 帧 ELA 异常", "high")

        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            f"ELA 分析完成，平均误差: {avg_err:.4f}",
            {"avg_error": avg_err, "max_error": max_err_val},
            viz_path=heatmap_path
        ))
        return result
