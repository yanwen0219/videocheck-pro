"""
VideoCheck Pro - 光流分析模块
"""
import numpy as np
import cv2
from pathlib import Path
from .base import Analyzer, AnalysisResult, RiskLevel

class OpticalFlowAnalyzer(Analyzer):
    """分析视频光流，检测运动连续性、方向异常等"""

    @property
    def name(self) -> str:
        return "光流分析"

    def analyze(self) -> AnalysisResult:
        result = self.result
        result.weight = 0.10
        cap = cv2.VideoCapture(self.video_path_str)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        sample_step = max(1, total // 300) if total > 300 else 1

        flow_magnitudes = []
        flow_angles = []
        prev_gray = None
        checked = 0

        for i in range(0, total, sample_step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                continue
            checked += 1
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.resize(gray, (320, 180))
            if prev_gray is not None:
                flow = cv2.calcOpticalFlowFarneback(
                    prev_gray, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0
                )
                mag, ang = cv2.cartToPolar(flow[..., 0], flow[..., 1])
                flow_magnitudes.append(float(np.mean(mag)))
                flow_angles.append(float(np.mean(ang)))
            prev_gray = gray

        cap.release()

        # 运动连续性分析
        motion_anomalies = 0
        if flow_magnitudes:
            mag_mean = np.mean(flow_magnitudes)
            mag_std = np.std(flow_magnitudes)
            direction_changes = 0
            for j in range(1, len(flow_angles)):
                angle_diff = abs(flow_angles[j] - flow_angles[j-1])
                if angle_diff > np.pi * 0.8:
                    direction_changes += 1
            motion_anomalies = sum(1 for m in flow_magnitudes if abs(m - mag_mean) > 3 * mag_std)
        else:
            mag_mean = 0
            mag_std = 0
            direction_changes = 0

        # 生成光流热力图
        heatmap_path = None
        if flow_magnitudes:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6))
            ax1.plot(flow_magnitudes, "b-", alpha=0.7)
            ax1.axhline(y=float(mag_mean), color="r", linestyle="--", alpha=0.5, label=f"均值: {mag_mean:.3f}")
            ax1.set_xlabel("采样帧序号")
            ax1.set_ylabel("平均运动幅度")
            ax1.set_title("光流运动幅度")
            ax1.legend()
            ax1.grid(True, alpha=0.3)
            ax2.plot(flow_angles, "g-", alpha=0.7)
            ax2.set_xlabel("采样帧序号")
            ax2.set_ylabel("平均运动方向 (rad)")
            ax2.set_title("光流运动方向")
            ax2.grid(True, alpha=0.3)
            plt.tight_layout()
            heatmap_path = str(self.output_dir / "heatmap" / "optical_flow.png")
            plt.savefig(heatmap_path, dpi=150, bbox_inches="tight")
            plt.close()

        result.details = {
            "frames_analyzed": checked,
            "motion_stats": {
                "mean_magnitude": round(float(mag_mean), 4),
                "std_magnitude": round(float(mag_std), 4),
                "motion_anomalies": motion_anomalies,
            },
            "direction_analysis": {
                "mean_angle": round(float(np.mean(flow_angles)), 4) if flow_angles else 0,
                "direction_changes": direction_changes,
            },
            "heatmap_path": heatmap_path,
        }

        score = 100.0
        if motion_anomalies > len(flow_magnitudes) * 0.1:
            score -= 20
            self._add_anomaly(f"运动异常帧占比过高 ({motion_anomalies}/{len(flow_magnitudes)})", "high")
        if direction_changes > len(flow_angles) * 0.3:
            score -= 10
            self._add_anomaly("运动方向变化频繁，可能存在帧操作", "warning")

        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            f"光流分析完成，运动幅度均值: {float(mag_mean):.4f}",
            result.details,
            viz_path=heatmap_path
        ))
        return result
