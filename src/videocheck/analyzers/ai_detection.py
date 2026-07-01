"""
VideoCheck Pro - AI 生成检测模块
"""
import numpy as np
from pathlib import Path
from .base import Analyzer, AnalysisResult, RiskLevel

class AIDetectionAnalyzer(Analyzer):
    """AI 生成/DeepFake 检测：集成多种模型分析"""

    SUPPORTED_MODELS = {
        "VideoMAE": {"type": "video", "version": "1.0"},
        "EfficientNet": {"type": "frame", "version": "1.0"},
        "Xception": {"type": "frame", "version": "1.0"},
        "ConvNeXt": {"type": "frame", "version": "1.0"},
        "MesoNet": {"type": "frame", "version": "1.0"},
    }

    @property
    def name(self) -> str:
        return "AI 生成检测"

    def analyze(self) -> AnalysisResult:
        result = self.result
        result.weight = 0.20
        from ..utils.ffmpeg_helper import FFmpegHelper
        ff = FFmpegHelper()
        info = ff.get_video_info(self.video_path_str)
        streams = info.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"), {})
        fps_parts = video.get("r_frame_rate", "0/1").split("/")
        fps = round(float(fps_parts[0]) / float(fps_parts[1]), 3) if len(fps_parts) == 2 else 0
        duration = float(info.get("format", {}).get("duration", 0) or 0)
        total_frames = int(duration * fps) if duration > 0 and fps > 0 else 0

        # 基于规则的特征分析（无模型权重时）
        import cv2
        cap = cv2.VideoCapture(self.video_path_str)
        sample_step = max(1, total_frames // 100) if total_frames > 100 else 1
        blur_scores = []
        color_consistency = []
        checked = 0

        for i in range(0, total_frames, sample_step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                continue
            checked += 1
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            blur_scores.append(lap_var)
            mean_color = np.mean(frame, axis=(0, 1))
            color_consistency.append(mean_color)
        cap.release()

        # 特征分析
        blur_mean = float(np.mean(blur_scores)) if blur_scores else 0
        blur_std = float(np.std(blur_scores)) if blur_scores else 0

        color_variance = 0
        if color_consistency:
            color_array = np.array(color_consistency)
            color_variance = float(np.mean(np.std(color_array, axis=0)))

        frame_anomaly_ratio = 0
        if blur_scores:
            threshold = blur_mean * 0.5
            low_blur_frames = sum(1 for b in blur_scores if b < threshold)
            frame_anomaly_ratio = low_blur_frames / len(blur_scores)

        deepfake_indicators = []
        if blur_mean < 20:
            deepfake_indicators.append("整体模糊度偏低，可能存在 AI 生成")
        if blur_std > blur_mean * 1.5:
            deepfake_indicators.append("帧间模糊度变化异常，可能存在拼接")
        if frame_anomaly_ratio > 0.3:
            deepfake_indicators.append("大量帧模糊度异常")

        result.details = {
            "frames_analyzed": checked,
            "total_frames_est": total_frames,
            "duration": duration,
            "fps": fps,
            "resolution": f'{video.get("width", 0)}x{video.get("height", 0)}',
            "models_available": list(self.SUPPORTED_MODELS.keys()),
            "models_loaded": [],
            "model_results": {},
            "feature_analysis": {
                "blur_mean": round(blur_mean, 4),
                "blur_std": round(blur_std, 4),
                "color_variance": round(color_variance, 4),
                "frame_anomaly_ratio": round(frame_anomaly_ratio, 4),
            },
            "deepfake_indicators": deepfake_indicators,
            "model_weights_note": "模型权重未加载，使用特征分析替代",
        }

        score = 100.0
        if deepfake_indicators:
            deduction = min(len(deepfake_indicators) * 15, 60)
            score -= deduction
            for ind in deepfake_indicators:
                self._add_anomaly(ind, "high")

        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            "AI 生成检测完成（特征分析模式）",
            {"deepfake_indicators": len(deepfake_indicators), "score": result.score}
        ))
        return result
