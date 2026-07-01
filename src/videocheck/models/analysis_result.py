"""
VideoCheck Pro - 综合分析结果模型
"""

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional
from videocheck.analyzers.base import AnalysisResult, RiskLevel


@dataclass
class ComprehensiveResult:
    """综合分析结果"""

    video_path: str
    evidence_id: str = ""
    analysis_time: str = ""
    software_version: str = "VideoCheck Pro V3.1.2"

    # 真实性评分 (0-100)
    authenticity_score: float = 100.0
    tamper_risk: float = 0.0
    confidence_level: str = "A+"

    # 各模块结果
    module_results: Dict[str, AnalysisResult] = field(default_factory=dict)

    # 所有异常汇总
    all_anomalies: List[Dict[str, Any]] = field(default_factory=list)

    # 证据链
    evidence_chain: List[Dict[str, Any]] = field(default_factory=list)

    # 综合结论
    conclusion: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典（用于 JSON 输出）"""
        return {
            "evidence_id": self.evidence_id,
            "analysis_time": self.analysis_time,
            "software_version": self.software_version,
            "video_path": self.video_path,
            "authenticity_score": round(self.authenticity_score, 2),
            "tamper_risk": round(self.tamper_risk, 2),
            "confidence_level": self.confidence_level,
            "conclusion": self.conclusion,
            "modules": {
                name: result.to_dict()
                for name, result in self.module_results.items()
            },
            "total_anomalies": len(self.all_anomalies),
            "anomalies": self.all_anomalies,
            "evidence_chain": self.evidence_chain,
        }

    def save_json(self, output_path: str) -> None:
        """保存为 JSON 文件"""
        import json
        data = self.to_dict()
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
