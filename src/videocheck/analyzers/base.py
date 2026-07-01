"""
VideoCheck Pro - Analyzer 基类

所有分析模块必须继承自 Analyzer 基类，实现统一的接口。
"""

from __future__ import annotations

import abc
import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class RiskLevel(Enum):
    """风险等级枚举"""
    NONE = "无风险"
    LOW = "低风险"
    MEDIUM = "中风险"
    HIGH = "高风险"
    CRITICAL = "严重风险"


@dataclass
class AnalysisEvidence:
    """分析证据 - 用于证据链追踪"""
    module_name: str
    description: str
    source_data: Dict[str, Any] = field(default_factory=dict)
    visualization_path: Optional[str] = None
    frame_index: Optional[int] = None
    confidence: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "module_name": self.module_name,
            "description": self.description,
            "source_data": self.source_data,
            "visualization_path": self.visualization_path,
            "frame_index": self.frame_index,
            "confidence": self.confidence,
        }


@dataclass
class AnalysisResult:
    """模块分析结果"""
    module_name: str
    status: str = "pending"
    score: float = 100.0
    risk_level: RiskLevel = RiskLevel.NONE
    risk_score: float = 0.0
    weight: float = 1.0
    details: Dict[str, Any] = field(default_factory=dict)
    anomalies: List[Dict[str, Any]] = field(default_factory=list)
    evidence: List[AnalysisEvidence] = field(default_factory=list)
    error_message: Optional[str] = None
    execution_time: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "module_name": self.module_name,
            "status": self.status,
            "score": self.score,
            "risk_level": self.risk_level.value,
            "risk_score": self.risk_score,
            "weight": self.weight,
            "details": self.details,
            "anomalies": self.anomalies,
            "evidence_count": len(self.evidence),
            "error": self.error_message,
            "execution_time": self.execution_time,
        }


class Analyzer(abc.ABC):
    """所有分析模块的抽象基类"""

    def __init__(self, video_path: str, output_dir: str = "."):
        self.video_path = Path(video_path)
        self.output_dir = Path(output_dir)
        self.video_path_str = str(self.video_path)
        self.result = AnalysisResult(module_name=self.__class__.__name__)
        self._create_output_dirs()

    @property
    @abc.abstractmethod
    def name(self) -> str:
        ...

    @abc.abstractmethod
    def analyze(self) -> AnalysisResult:
        ...

    def _create_output_dirs(self) -> None:
        dirs = ["reports", "images", "frames", "heatmap", "json", "logs", "temp"]
        for d in dirs:
            (self.output_dir / d).mkdir(parents=True, exist_ok=True)

    def _evidence(self, description: str, source_data: Optional[Dict[str, Any]] = None,
                  viz_path: Optional[str] = None, confidence: float = 0.0) -> AnalysisEvidence:
        return AnalysisEvidence(
            module_name=self.name,
            description=description,
            source_data=source_data or {},
            visualization_path=viz_path,
            confidence=confidence
        )

    def _add_anomaly(self, description: str, severity: str = "info",
                     detail: Optional[Dict[str, Any]] = None) -> None:
        self.result.anomalies.append({
            "description": description,
            "severity": severity,
            "detail": detail or {},
        })

    def _calculate_risk_level(self, score: float) -> RiskLevel:
        if score >= 95:
            return RiskLevel.NONE
        elif score >= 80:
            return RiskLevel.LOW
        elif score >= 60:
            return RiskLevel.MEDIUM
        elif score >= 30:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL

    def run(self) -> AnalysisResult:
        start = time.time()
        self.result.status = "running"
        try:
            self.result = self.analyze()
            self.result.status = "completed"
        except Exception as e:
            self.result.status = "error"
            self.result.error_message = str(e)
            self.result.score = 0.0
            self.result.risk_level = RiskLevel.CRITICAL
            self.result.risk_score = 100.0
        finally:
            self.result.execution_time = round(time.time() - start, 3)
        return self.result

    def get_output_path(self, subdir: str, filename: str) -> Path:
        return self.output_dir / subdir / filename
