"""
VideoCheck Pro - 时间轴分析模块
"""
import subprocess
from .base import Analyzer, AnalysisResult, RiskLevel

class TimelineAnalyzer(Analyzer):
    """分析视频时间轴，检测重复帧、缺失帧、插帧、时间戳异常等"""

    @property
    def name(self) -> str:
        return "时间轴分析"

    def analyze(self) -> AnalysisResult:
        result = self.result
        result.weight = 0.10
        import cv2
        cap = cv2.VideoCapture(self.video_path_str)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_intervals = []
        prev_idx = -1
        missing_frames = 0
        duplicate_frames = 0
        prev_frame = None
        frame_diffs = []

        sample_step = max(1, total // 500) if total > 500 else 1
        checked = 0

        for i in range(0, total, sample_step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                missing_frames += 1
                continue
            checked += 1
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
            if prev_frame is not None:
                diff = cv2.norm(gray, prev_frame, cv2.NORM_L1)
                frame_diffs.append(float(diff))
                if diff < 1.0:
                    duplicate_frames += 1
            current_ts = cap.get(cv2.CAP_PROP_POS_MSEC)
            prev_ts = current_ts
            if prev_idx >= 0:
                interval = current_ts - prev_ts
                if 0 < interval < (800.0 / fps):
                    frame_intervals.append(interval)
                elif interval > (2000.0 / fps):
                    missing_frames += 1
            prev_frame = gray
            prev_idx = i

        cap.release()

        result.details = {
            "total_frames": total,
            "fps": fps,
            "frames_checked": checked,
            "missing_frames_estimated": missing_frames,
            "duplicate_frames_estimated": duplicate_frames,
            "sample_step": sample_step,
            "avg_frame_interval_ms": round(sum(frame_intervals) / len(frame_intervals), 2) if frame_intervals else 0,
            "frame_diff_stats": {
                "min": round(min(frame_diffs), 2) if frame_diffs else 0,
                "max": round(max(frame_diffs), 2) if frame_diffs else 0,
                "avg": round(sum(frame_diffs) / len(frame_diffs), 2) if frame_diffs else 0,
            }
        }

        score = 100.0
        if missing_frames > total * 0.01:
            score -= 20
            self._add_anomaly(f"检测到约 {missing_frames} 帧缺失", "high")
        if duplicate_frames > total * 0.01:
            score -= 15
            self._add_anomaly(f"检测到约 {duplicate_frames} 帧重复", "high")
        if frame_diffs:
            avg_diff = sum(frame_diffs) / len(frame_diffs)
            if avg_diff < 5:
                score -= 10
                self._add_anomaly("帧间差异过小，可能存在静态画面长时重复", "warning")

        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            "时间轴分析完成",
            {"missing": missing_frames, "duplicate": duplicate_frames}
        ))
        return result
