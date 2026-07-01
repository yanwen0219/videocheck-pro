"""
VideoCheck Pro - Metadata 元数据分析模块
"""
from typing import Any, Dict
from .base import Analyzer, AnalysisResult, RiskLevel

class MetadataAnalyzer(Analyzer):
    """读取并分析视频元数据，判断可能的来源设备/软件"""

    SOFTWARE_SIGNATURES = {
        "剪映": ["jianying", "capcut", "com.veed"],
        "Premiere": ["adobe premiere", "premiere pro", "adobe"],
        "Final Cut": ["final cut", "apple pro", "com.apple"],
        "DaVinci": ["davinci", "blackmagic", "resolve"],
        "FFmpeg": ["ffmpeg", "lavf"],
        "CapCut": ["capcut", "com.bytes"],
        "Adobe Media Encoder": ["adobe media encoder", "ame "],
        "Media Encoder": ["media encoder"],
    }

    @property
    def name(self) -> str:
        return "Metadata 分析"

    def analyze(self) -> AnalysisResult:
        from ..utils.ffmpeg_helper import FFmpegHelper
        result = self.result
        result.weight = 0.05
        ff = FFmpegHelper()
        info = ff.get_video_info(self.video_path_str)
        fmt = info.get("format", {})
        tags = fmt.get("tags", {})
        streams = info.get("streams", [])
        video_tags = {}
        for s in streams:
            if s.get("codec_type") == "video":
                video_tags = s.get("tags", {})
                break

        all_tags = {**tags, **video_tags}
        creation_time = all_tags.get("creation_time", "未知")
        modify_time = all_tags.get("modify_time", "未知")
        encoder = all_tags.get("encoder", "未知")
        encoder_args = all_tags.get("encoder_args", "未知")
        writing_lib = all_tags.get("writing_lib", "未知")
        muxer = fmt.get("format_name", "未知")
        major_brand = all_tags.get("major_brand", "未知")
        compatible_brands = all_tags.get("compatible_brands", "未知")
        model = all_tags.get("model", "未知")
        make = all_tags.get("make", "未知")
        software = all_tags.get("software", "未知")
        comment = all_tags.get("comment", "未知")
        location = all_tags.get("location", "未知")

        # 检测来源
        source_detected = self._detect_source(all_tags)
        risk_explanation = self._source_risk_explanation(source_detected)

        result.details = {
            "creation_time": creation_time,
            "modify_time": modify_time,
            "encoder": encoder,
            "encoder_args": encoder_args,
            "writing_library": writing_lib,
            "muxer": muxer,
            "major_brand": major_brand,
            "compatible_brands": compatible_brands,
            "model": model,
            "make": make,
            "software": software,
            "comment": comment,
            "location": location,
            "source_detected": source_detected,
            "risk_explanation": risk_explanation,
            "all_tags": {k: str(v) for k, v in all_tags.items()},
        }

        # 评分
        score = 100.0
        if source_detected in ["FFmpeg", "剪映", "CapCut"]:
            score -= 10
            self._add_anomaly(f"检测到视频可能来自 {source_detected}，存在编辑可能", "warning")
        if encoder.lower() != "未知" and "ffmpeg" in encoder.lower():
            score -= 5
        if "lavf" in str(all_tags).lower():
            score -= 5

        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            f"元数据分析完成，检测到来源: {source_detected}",
            {"encoder": encoder, "creation_time": creation_time}
        ))
        return result

    def _detect_source(self, tags: Dict[str, str]) -> str:
        """检测视频来源"""
        tag_str = str(tags).lower()
        sources_found = []
        for source, keywords in self.SOFTWARE_SIGNATURES.items():
            for kw in keywords:
                if kw in tag_str:
                    sources_found.append(source)
                    break
        if sources_found:
            return " + ".join(sources_found)
        if "iphone" in tag_str or "android" in tag_str or "samsung" in tag_str:
            return "手机拍摄"
        if "dj" in tag_str or "drone" in tag_str:
            return "无人机"
        if "hik" in tag_str or "dahua" in tag_str or "camera" in tag_str.lower():
            return "监控设备"
        return "未知来源"

    def _source_risk_explanation(self, source: str) -> str:
        high_risk = ["剪映", "CapCut", "Premiere", "Final Cut", "DaVinci", "FFmpeg"]
        if source in high_risk or any(h in source for h in high_risk):
            return f"检测到 {source} 编辑痕迹，该视频很可能经过后期处理，需重点关注"
        if source in ["手机拍摄", "无人机", "监控设备"]:
            return f"视频可能来自{source}，需进一步验证设备来源真实性"
        return "未检测到明确编辑痕迹，需结合其他模块综合分析"
