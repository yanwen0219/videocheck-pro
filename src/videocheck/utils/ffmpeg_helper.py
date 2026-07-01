"""
VideoCheck Pro - FFmpeg/FFprobe 工具封装
"""

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List


class FFmpegHelper:
    """FFmpeg/FFprobe 调用的封装类"""

    def __init__(self, ffprobe_path: str = "ffprobe", ffmpeg_path: str = "ffmpeg"):
        self.ffprobe_path = ffprobe_path
        self.ffmpeg_path = ffmpeg_path

    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """使用 ffprobe 获取视频的完整信息"""
        cmd = [
            self.ffprobe_path,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            video_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            raise RuntimeError(f"FFprobe 失败: {result.stderr}")
        return json.loads(result.stdout)

    def get_frames_count(self, video_path: str) -> int:
        """获取视频总帧数"""
        cmd = [
            self.ffprobe_path,
            "-v", "error",
            "-select_streams", "v:0",
            "-count_packets",
            "-show_entries", "stream=nb_read_packets",
            "-of", "csv=p=0",
            video_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        try:
            return int(result.stdout.strip())
        except (ValueError, TypeError):
            return 0

    def extract_frame(self, video_path: str, output_path: str,
                      time_sec: float = 0.0) -> str:
        """提取指定时间的视频帧"""
        cmd = [
            self.ffmpeg_path,
            "-y",
            "-ss", str(time_sec),
            "-i", video_path,
            "-vframes", "1",
            "-q:v", "2",
            output_path
        ]
        subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return output_path

    def extract_keyframes(self, video_path: str, output_dir: str,
                          prefix: str = "kf") -> List[str]:
        """提取所有关键帧"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        output_pattern = str(Path(output_dir) / f"{prefix}_%04d.png")
        cmd = [
            self.ffmpeg_path,
            "-y",
            "-i", video_path,
            "-vf", "select=eq(pict_type\\,I)",
            "-vsync", "vfr",
            "-q:v", "2",
            output_pattern
        ]
        subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        frames = sorted(Path(output_dir).glob(f"{prefix}_*.png"))
        return [str(f) for f in frames]

    def get_bitrate_info(self, video_path: str) -> Dict[str, Any]:
        """获取视频码率信息"""
        info = self.get_video_info(video_path)
        format_info = info.get("format", {})
        bitrate = format_info.get("bit_rate", "0")
        duration = format_info.get("duration", "0")
        size = format_info.get("size", "0")
        streams = info.get("streams", [])
        video_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
        audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
        return {
            "total_bitrate": int(bitrate) if bitrate.isdigit() else 0,
            "duration": float(duration) if duration.replace(".", "").isdigit() else 0.0,
            "size": int(size) if size.isdigit() else 0,
            "video_bitrate": int(video_stream.get("bit_rate", 0)),
            "audio_bitrate": int(audio_stream.get("bit_rate", 0)),
            "audio_sample_rate": audio_stream.get("sample_rate", "0"),
        }

    def extract_audio(self, video_path: str, output_path: str) -> str:
        """提取音频为 WAV 格式"""
        cmd = [
            self.ffmpeg_path,
            "-y",
            "-i", video_path,
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "44100",
            "-ac", "2",
            output_path
        ]
        subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return output_path
