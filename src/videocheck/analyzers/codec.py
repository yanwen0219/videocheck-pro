"""
VideoCheck Pro - 编码分析模块
"""
from .base import Analyzer, AnalysisResult, RiskLevel

class CodecAnalyzer(Analyzer):
    """分析视频编码参数，检测重编码、双重压缩等异常"""

    @property
    def name(self) -> str:
        return "编码分析"

    def analyze(self) -> AnalysisResult:
        from ..utils.ffmpeg_helper import FFmpegHelper
        result = self.result
        result.weight = 0.10
        ff = FFmpegHelper()
        info = ff.get_video_info(self.video_path_str)
        streams = info.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"), {})
        codec = video.get("codec_name", "未知")
        profile = video.get("profile", "未知")
        level = video.get("level", 0)
        pix_fmt = video.get("pix_fmt", "未知")
        color_space = video.get("color_space", "未知")
        color_transfer = video.get("color_transfer", "未知")
        color_primaries = video.get("color_primaries", "未知")
        field_order = video.get("field_order", "未知")
        cabac = video.get("cabac", 0)
        refs = video.get("refs", 0)
        b_frames = video.get("b_frames", -1)
        has_b_frames = video.get("has_b_frames", 0)
        codec_tag = video.get("codec_tag_string", "未知")
        r_frame_rate = video.get("r_frame_rate", "0/1")
        avg_frame_rate = video.get("avg_frame_rate", "0/1")

        qp_info = {}
        side_data = video.get("side_data_list", [])
        for sd in side_data:
            if "qp" in str(sd).lower():
                qp_info = sd

        result.details = {
            "codec": codec,
            "codec_tag": codec_tag,
            "profile": profile,
            "level": level,
            "pix_fmt": pix_fmt,
            "color_space": color_space,
            "color_transfer": color_transfer,
            "color_primaries": color_primaries,
            "field_order": field_order,
            "cabac": bool(cabac),
            "refs": refs,
            "b_frames": b_frames if b_frames >= 0 else has_b_frames,
            "has_b_frames": bool(has_b_frames),
            "r_frame_rate": r_frame_rate,
            "avg_frame_rate": avg_frame_rate,
            "qp_info": qp_info,
            "bitrate_mode": "VBR" if video.get("bit_rate") else "CBR",
        }

        # 检测异常
        score = 100.0
        anomalies = []

        try:
            r_parts = r_frame_rate.split("/")
            a_parts = avg_frame_rate.split("/")
            if len(r_parts) == 2 and len(a_parts) == 2:
                r_val = float(r_parts[0]) / float(r_parts[1])
                a_val = float(a_parts[0]) / float(a_parts[1])
                if abs(r_val - a_val) > 0.5:
                    anomalies.append("帧率不一致，可能存在帧操作")
                    score -= 15
        except (ValueError, ZeroDivisionError):
            pass

        if has_b_frames and b_frames == -1:
            anomalies.append("B帧信息异常")
            score -= 5
        if codec == "未知":
            anomalies.append("无法识别编码格式，视频可能损坏")
            score -= 30
        if level == 0 and codec != "未知":
            anomalies.append("编码 Level 信息丢失")
            score -= 5

        for a in anomalies:
            self._add_anomaly(a, "warning")
        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            f"编码分析完成，编码器: {codec}, Profile: {profile}",
            result.details
        ))
        return result
