"""
VideoCheck Pro - 关键帧分析模块
"""
from .base import Analyzer, AnalysisResult, RiskLevel

class KeyframeAnalyzer(Analyzer):
    """提取和分析关键帧"""

    @property
    def name(self) -> str:
        return "关键帧分析"

    def analyze(self) -> AnalysisResult:
        from ..utils.ffmpeg_helper import FFmpegHelper
        result = self.result
        result.weight = 0.05
        ff = FFmpegHelper()
        frames_dir = str(self.output_dir / "frames")
        keyframes = ff.extract_keyframes(self.video_path_str, frames_dir)
        info = ff.get_video_info(self.video_path_str)
        streams = info.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"), {})

        gop_size = None
        if "gop_size" in video:
            gop_size = video["gop_size"]
        elif video.get("codec_name"):
            gop_size = len(keyframes) if keyframes else 0

        result.details = {
            "total_keyframes": len(keyframes),
            "keyframe_positions": keyframes,
            "gop_size": gop_size,
            "keyframe_intervals": self._calculate_intervals(keyframes),
            "has_keyframes": len(keyframes) > 0,
        }

        score = 100.0
        if len(keyframes) == 0:
            score -= 30
            self._add_anomaly("未提取到关键帧，视频可能异常", "critical")
        elif gop_size and gop_size > 250:
            score -= 10
            self._add_anomaly(f"GOP 过大 ({gop_size})，可能存在帧操作", "warning")

        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            f"关键帧分析完成，共提取 {len(keyframes)} 个关键帧",
            {"keyframes_count": len(keyframes), "gop": gop_size}
        ))
        return result

    def _calculate_intervals(self, keyframes: list) -> dict:
        intervals = []
        for i in range(1, len(keyframes)):
            try:
                n1 = int(keyframes[i-1].split("_")[-1].split(".")[0])
                n2 = int(keyframes[i].split("_")[-1].split(".")[0])
                intervals.append(n2 - n1)
            except (ValueError, IndexError):
                pass
        if intervals:
            return {
                "min": min(intervals),
                "max": max(intervals),
                "avg": round(sum(intervals) / len(intervals), 1),
                "count": len(intervals),
            }
        return {}
