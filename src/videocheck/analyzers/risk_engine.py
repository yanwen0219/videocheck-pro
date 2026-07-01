"""
VideoCheck Pro - 综合风险引擎模块
"""
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from .base import Analyzer, AnalysisResult, RiskLevel


class RiskEngine:
    """综合风险引擎：接收所有模块分析结果，计算加权评分"""

    # 默认权重配置
    DEFAULT_WEIGHTS = {
        "IntegrityAnalyzer": 0.05,
        "VideoInfoAnalyzer": 0.05,
        "MetadataAnalyzer": 0.05,
        "CodecAnalyzer": 0.10,
        "TimelineAnalyzer": 0.10,
        "KeyframeAnalyzer": 0.05,
        "ELAAnalyzer": 0.10,
        "CompressionAnalyzer": 0.15,
        "NoiseAnalyzer": 0.10,
        "OpticalFlowAnalyzer": 0.10,
        "TamperAnalyzer": 0.10,
        "AIDetectionAnalyzer": 0.20,
        "FaceAnalysisAnalyzer": 0.10,
        "AudioAnalyzer": 0.10,
    }

    def __init__(self, video_path: str, output_dir: str = "."):
        self.video_path = video_path
        self.output_dir = Path(output_dir)
        self.video_name = Path(video_path).name

    def calculate(self, results: Dict[str, AnalysisResult]) -> Dict[str, Any]:
        """计算综合评分"""
        total_score = 0.0
        total_weight = 0.0
        all_anomalies = []
        module_scores = {}

        for module_name, result in results.items():
            if result.status == "error":
                continue
            weight = self.DEFAULT_WEIGHTS.get(module_name, 0.05)
            # 使用模块输出的实际权重
            actual_weight = getattr(result, "weight", weight)
            total_score += result.score * actual_weight
            total_weight += actual_weight
            module_scores[module_name] = {
                "score": result.score,
                "risk_score": result.risk_score,
                "risk_level": result.risk_level.value,
                "weight": actual_weight,
            }
            for anomaly in result.anomalies:
                all_anomalies.append({
                    "module": module_name,
                    **anomaly
                })

        final_score = total_score / total_weight if total_weight > 0 else 100.0
        tamper_risk = 100.0 - final_score

        # 可信等级
        if final_score >= 95:
            confidence_level = "A+"
        elif final_score >= 90:
            confidence_level = "A"
        elif final_score >= 80:
            confidence_level = "B+"
        elif final_score >= 70:
            confidence_level = "B"
        elif final_score >= 60:
            confidence_level = "C"
        else:
            confidence_level = "D"

        # 综合结论
        conclusion = self._generate_conclusion(final_score, tamper_risk, all_anomalies)

        return {
            "authenticity_score": round(final_score, 2),
            "tamper_risk": round(tamper_risk, 2),
            "confidence_level": confidence_level,
            "module_scores": module_scores,
            "all_anomalies": all_anomalies,
            "conclusion": conclusion,
            "total_anomalies": len(all_anomalies),
        }

    def _generate_conclusion(self, score: float, risk: float,
                              anomalies: List) -> str:
        """生成综合结论文本"""
        if score >= 95:
            level_text = "该视频真实性极高，未检测到明显篡改痕迹。"
        elif score >= 85:
            level_text = "该视频整体真实性较高，存在少量需关注的异常。"
        elif score >= 70:
            level_text = "该视频存在一定可疑痕迹，建议结合原始素材进一步分析。"
        elif score >= 50:
            level_text = "该视频存在多项篡改指标，高度怀疑经过编辑处理。"
        else:
            level_text = "该视频极可能经过深度篡改或 AI 生成，不建议作为有效证据。"
        anomaly_detail = ""
        if anomalies:
            critical = [a for a in anomalies if a.get("severity") in ("critical", "high")]
            if critical:
                anomaly_detail = f"其中严重/高风险的异常 {len(critical)} 项。"
        return f"{level_text} 真实性评分 {score:.2f}%，篡改风险 {risk:.2f}%。{anomaly_detail}"
