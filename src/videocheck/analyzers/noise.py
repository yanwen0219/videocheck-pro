"""
VideoCheck Pro - 噪声分析模块
"""
import numpy as np
import cv2
from pathlib import Path
from .base import Analyzer, AnalysisResult, RiskLevel

class NoiseAnalyzer(Analyzer):
    """分析视频噪声一致性，检测局部噪声异常"""

    @property
    def name(self) -> str:
        return "噪声分析"

    def analyze(self) -> AnalysisResult:
        result = self.result
        result.weight = 0.10
        cap = cv2.VideoCapture(self.video_path_str)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        noise_residuals = []
        local_noise_stats = []
        sample_step = max(1, total // 100) if total > 100 else 1
        checked = 0

        for i in range(0, total, sample_step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                continue
            checked += 1
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.resize(gray, (256, 256))
            gray = np.float32(gray)

        # 高通滤波提取噪声
            blur = cv2.GaussianBlur(gray, (5, 5), 0)
            noise = gray - blur
            noise_residuals.append(float(np.std(noise)))

        # 分块分析局部噪声
            h, w = noise.shape
            block_size = 32
            local_vars = []
            for by in range(0, h, block_size):
                for bx in range(0, w, block_size):
                    block = noise[by:min(by+block_size, h), bx:min(bx+block_size, w)]
                    if block.size > 0:
                        local_vars.append(float(np.var(block)))
            if local_vars:
                local_noise_stats.append({
                    "mean_var": float(np.mean(local_vars)),
                    "std_var": float(np.std(local_vars)),
                    "max_var": float(np.max(local_vars)),
                })

        cap.release()

        # 噪声一致性评分
        if noise_residuals:
            overall_noise_std = float(np.std(noise_residuals))
            overall_noise_mean = float(np.mean(noise_residuals))
            high_noise_frames = sum(1 for n in noise_residuals if n > overall_noise_mean * 2)
        else:
            overall_noise_std = 0
            overall_noise_mean = 0
            high_noise_frames = 0

        # 局部噪声不一致性
        local_inconsistencies = 0
        if local_noise_stats:
            local_stds = [l["std_var"] for l in local_noise_stats]
            mean_local_std = np.mean(local_stds) if local_stds else 0
            local_inconsistencies = sum(1 for s in local_stds if s > mean_local_std * 2)

        result.details = {
            "frames_analyzed": checked,
            "noise_stats": {
                "mean": round(overall_noise_mean, 4),
                "std": round(overall_noise_std, 4),
                "high_noise_frames": high_noise_frames,
            },
            "local_noise": {
                "inconsistencies": local_inconsistencies,
                "block_size": 32,
            },
            "noise_consistency_score": round(max(0, 100 - overall_noise_std * 20), 2),
        }

        score = 100.0
        if overall_noise_std > 2.0:
            score -= 20
            self._add_anomaly(f"噪声一致性差 (std={overall_noise_std:.2f})，可能存在局部篡改", "high")
        if local_inconsistencies > 5:
            score -= 15
            self._add_anomaly(f"检测到 {local_inconsistencies} 处局部噪声异常", "high")

        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            f"噪声分析完成，噪声标准差: {overall_noise_std:.4f}",
            result.details
        ))
        return result
