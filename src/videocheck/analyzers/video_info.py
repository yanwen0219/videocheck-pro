"""
VideoCheck Pro - 视频基础信息提取模块
"""
from typing import Any, Dict
from .base import Analyzer, AnalysisResult, RiskLevel

class VideoInfoAnalyzer(Analyzer):
    """提取视频基础信息：分辨率、时长、FPS、码率等"""

    @property
    def name(self) -> str:
        return "视频基础信息"

    def analyze(self) -> AnalysisResult:
        from ..utils.ffmpeg_helper import FFmpegHelper
        from ..utils.helpers import format_file_size
        result = self.result
        result.weight = 0.05
        ff = FFmpegHelper()
        info = ff.get_video_info(self.video_path_str)
        streams = info.get("streams", [])
        video_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
        audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
        fmt = info.get("format", {})
        dur = float(fmt.get("duration", 0) or 0)
        fps_parts = video_stream.get("r_frame_rate", "0/1").split("/")
        fps = round(float(fps_parts[0]) / float(fps_parts[1]), 3) if len(fps_parts) == 2 else 0
        total_frames = int(dur * fps) if dur > 0 else 0
        bitrate = int(fmt.get("bit_rate", 0) or 0)
        width = int(video_stream.get("width", 0) or 0)
        height = int(video_stream.get("height", 0) or 0)
        rotation = 0
        side_data = video_stream.get("side_data_list", [])
        for sd in side_data:
            if sd.get("side_data_type") == "Display Matrix":
                rotation = int(sd.get("rotation", 0))

        result.details = {
            "file_name": self.video_path.name,
            "file_size": self.video_path.stat().st_size,
            "file_size_formatted": format_file_size(self.video_path.stat().st_size),
            "duration": round(dur, 3),
            "duration_formatted": f"{int(dur // 60):02d}:{int(dur % 60):02d}.{int((dur % 1) * 1000):03d}",
            "fps": fps,
            "total_frames": total_frames,
            "bitrate": bitrate,
            "bitrate_formatted": f"{bitrate // 1000} kbps" if bitrate else "未知",
            "max_bitrate": int(video_stream.get("bit_rate", 0) or 0),
            "min_bitrate": int(video_stream.get("bit_rate", 0) or 0),
            "codec": video_stream.get("codec_name", "未知"),
            "codec_long": video_stream.get("codec_long_name", "未知"),
            "profile": video_stream.get("profile", "未知"),
            "level": video_stream.get("level", 0),
            "pix_fmt": video_stream.get("pix_fmt", "未知"),
            "color_space": video_stream.get("color_space", "未知"),
            "width": width,
            "height": height,
            "resolution": f"{width}x{height}",
            "rotation": rotation,
            "container": fmt.get("format_name", "未知"),
            "audio_codec": audio_stream.get("codec_name", "无音频"),
            "audio_bitrate": int(audio_stream.get("bit_rate", 0) or 0),
            "audio_sample_rate": audio_stream.get("sample_rate", "0"),
            "audio_channels": audio_stream.get("channels", 0),
        }
        result.evidence.append(self._evidence(
            "视频基础信息提取完成",
            {"duration": dur, "fps": fps, "resolution": f"{width}x{height}"}
        ))
        score = 100.0
        if total_frames == 0:
            score -= 20
            self._add_anomaly("无法获取视频帧数，视频可能已损坏", "warning")
        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        return result
