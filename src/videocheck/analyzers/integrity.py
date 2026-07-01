"""
VideoCheck Pro - 文件完整性分析模块
"""
from pathlib import Path
from .base import Analyzer, AnalysisResult, RiskLevel

class IntegrityAnalyzer(Analyzer):
    """文件完整性分析：计算 MD5/SHA1/SHA256/CRC32 等哈希值"""

    @property
    def name(self) -> str:
        return "文件完整性分析"

    def analyze(self) -> AnalysisResult:
        from ..utils.helpers import (
            calculate_md5, calculate_sha1, calculate_sha256,
            calculate_crc32, format_file_size, generate_evidence_id,
            get_file_creation_time, get_file_modify_time
        )
        result = self.result
        result.weight = 0.05
        file_path = str(self.video_path)
        p = Path(file_path)
        file_size = p.stat().st_size if p.exists() else 0

        md5_hash = calculate_md5(file_path)
        sha1_hash = calculate_sha1(file_path)
        sha256_hash = calculate_sha256(file_path)
        crc32_hash = calculate_crc32(file_path)
        evidence_id = generate_evidence_id()
        create_time = get_file_creation_time(file_path)
        modify_time = get_file_modify_time(file_path)

        result.details = {
            "file_name": p.name,
            "file_size": file_size,
            "file_size_formatted": format_file_size(file_size),
            "file_extension": p.suffix,
            "md5": md5_hash,
            "sha1": sha1_hash,
            "sha256": sha256_hash,
            "crc32": crc32_hash,
            "evidence_id": evidence_id,
            "create_time": create_time or "未知",
            "modify_time": modify_time or "未知",
        }
        result.evidence.append(self._evidence(
            "文件完整性哈希计算完成",
            {"md5": md5_hash, "sha256": sha256_hash, "crc32": crc32_hash}
        ))
        result.score = 100.0
        result.risk_level = RiskLevel.NONE
        result.risk_score = 0.0
        return result
