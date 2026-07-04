"""
VideoCheck Pro - 主窗口
"""

import os
import json
import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QMessageBox, QGroupBox, QComboBox, QLineEdit, QComboBox, QLineEdit,
    QSplitter, QApplication
)
from PySide6.QtCore import Qt, QTimer, Signal, Slot
from PySide6.QtGui import QFont

from .styles import DARK_STYLE
from .drop_area import DropArea
from .progress_panel import ProgressPanel
from .log_panel import LogPanel

from ..utils.logger import setup_logger, attach_gui_emitter
from ..utils.helpers import format_file_size, generate_evidence_id
from ..analyzers import (
    IntegrityAnalyzer, VideoInfoAnalyzer, MetadataAnalyzer,
    CodecAnalyzer, TimelineAnalyzer, KeyframeAnalyzer,
    ELAAnalyzer, CompressionAnalyzer, NoiseAnalyzer,
    OpticalFlowAnalyzer, TamperAnalyzer, AIDetectionAnalyzer,
    FaceAnalysisAnalyzer, AudioAnalyzer, RiskEngine
)
from ..report.fpdf_report import FPDFReportGenerator


logger = logging.getLogger("VideoCheck")


class MainWindow(QMainWindow):
    """VideoCheck Pro 主窗口"""

    update_progress_signal = Signal(int, str, str)
    update_log_signal = Signal(str)
    analysis_complete_signal = Signal(dict)

    def __init__(self):
        super().__init__()
        self.current_video: Optional[str] = None
        self.analysis_results: Dict[str, Any] = {}
        self.output_dir = Path.cwd()
        self._setup_signals()
        self._setup_ui()

    def _setup_signals(self):
        self.update_progress_signal.connect(self._on_update_progress)
        self.update_log_signal.connect(self._on_update_log)
        self.analysis_complete_signal.connect(self._on_analysis_complete)

    def _setup_ui(self):
        self.setWindowTitle("VideoCheck Pro - 数字视频真实性鉴定系统")
        self.setMinimumSize(1100, 750)
        self.setStyleSheet(DARK_STYLE)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(16, 12, 16, 12)
        main_layout.setSpacing(8)

        # 标题
        title = QLabel("VideoCheck Pro  专业数字视频真实性鉴定系统")
        title.setStyleSheet("""
            font-size: 22px; font-weight: bold;
            color: #d0d8e0; padding: 6px 0;
        """)
        main_layout.addWidget(title)

        # 拖拽区 + 视频信息
        top_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.drop_area = DropArea()
        self.drop_area.file_dropped.connect(self._on_file_dropped)
        top_splitter.addWidget(self.drop_area)

        # 视频信息面板
        info_group = QGroupBox("视频信息")
        info_layout = QVBoxLayout(info_group)
        self.info_label = QLabel("请选择或拖拽视频文件")
        self.info_label.setAlignment(Qt.AlignTop)
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("font-size: 12px; color: #a0a0c0; line-height: 1.6;")
        info_layout.addWidget(self.info_label)
        top_splitter.addWidget(info_group)
        top_splitter.setSizes([400, 300])
        main_layout.addWidget(top_splitter)

        # 按钮区
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        self.select_btn = QPushButton(" 选择视频  ")
        self.select_btn.clicked.connect(self._select_video)
        btn_layout.addWidget(self.select_btn)

        self.analyze_btn = QPushButton("  开始检测  ")
        self.analyze_btn.clicked.connect(self._start_analysis)
        self.analyze_btn.setEnabled(False)
        btn_layout.addWidget(self.analyze_btn)

        self.open_report_btn = QPushButton("  打开报告  ")
        self.open_report_btn.clicked.connect(self._open_report)
        self.open_report_btn.setEnabled(False)
        btn_layout.addWidget(self.open_report_btn)

        btn_layout.addStretch()
        main_layout.addLayout(btn_layout)

        # 进度面板
        self.progress_panel = ProgressPanel()
        main_layout.addWidget(self.progress_panel)


        # 自定义结论
        verdict_group = QGroupBox("自定义鉴定结论")
        verdict_layout = QVBoxLayout(verdict_group)
        verdict_layout.addWidget(QLabel("根据分析结果，输入您的鉴定意见："))
        self.verdict_combo = QComboBox()
        self.verdict_combo.addItems(["请选择", "已篡改", "未篡改", "无法判断", "需进一步分析"])
        verdict_layout.addWidget(self.verdict_combo)
        verdict_layout.addWidget(QLabel("备注说明："))
        self.verdict_notes = QLineEdit()
        self.verdict_notes.setPlaceholderText("输入补充说明...")
        verdict_layout.addWidget(self.verdict_notes)
        main_layout.addWidget(verdict_group)
        # 日志面板
        log_group = QGroupBox("实时日志")
        log_layout = QVBoxLayout(log_group)
        self.log_panel = LogPanel()
        log_layout.addWidget(self.log_panel)
        main_layout.addWidget(log_group, stretch=1)

        # 附加 GUI 日志
        attach_gui_emitter(logger, self._on_log_callback)

    def _on_log_callback(self, msg: str):
        self.update_log_signal.emit(msg)

    @Slot(str)
    def _on_update_log(self, msg: str):
        self.log_panel.append_log(msg)

    @Slot(int, str, str)
    def _on_update_progress(self, value: int, status: str, module: str):
        self.progress_panel.update_progress(value, status, module)

    @Slot(dict)
    def _on_analysis_complete(self, data: dict):
        self.progress_panel.complete(data.get("authenticity_score", 0))
        self.open_report_btn.setEnabled(True)
        self.analyze_btn.setEnabled(True)
        self.select_btn.setEnabled(True)

        # 弹出完成提示
        score = data.get("authenticity_score", 0)
        level = data.get("confidence_level", "N/A")
        QMessageBox.information(
            self, "检测完成",
            f"\\u2713 鉴定完成！\\n\\n真实性评分：{score:.2f}%\\n可信等级：{level}\\n\\n报告已保存至 reports/ 目录"
        )

    def _select_video(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择视频文件", "",
            "视频文件 (*.mp4 *.mov *.avi *.mkv *.flv *.wmv *.mpeg *.m4v);;所有文件 (*.*)"
        )
        if file_path:
            self._on_file_dropped(file_path)

    def _on_file_dropped(self, file_path: str):
        self.current_video = file_path
        self.analyze_btn.setEnabled(True)
        self.open_report_btn.setEnabled(False)
        self.analysis_results = {}
        p = Path(file_path)
        size_str = format_file_size(p.stat().st_size)
        self.info_label.setText(
            f"<b>文件名：</b>{p.name}<br>" +
            f"<b>路径：</b>{p.parent}<br>" +
            f"<b>大小：</b>{size_str}<br>" +
            f"<b>格式：</b>{p.suffix.upper()}<br>" +
            f"<b>状态：</b>已就绪，等待检测"
        )
        logger.info(f"加载视频: {file_path}")
        self.progress_panel.reset()
        self.log_panel.clear_log()
        # Enable verdict group after analysis
        self.verdict_combo.setEnabled(True)
        self.verdict_notes.setEnabled(True)


    def _start_analysis(self):
        if not self.current_video:
            return

        self.analyze_btn.setEnabled(False)
        self.verdict_combo.setEnabled(False)
        self.verdict_notes.setEnabled(False)
        self.select_btn.setEnabled(False)
        self.open_report_btn.setEnabled(False)
        self.progress_panel.update_progress(0, "正在初始化分析...", "")

        thread = threading.Thread(target=self._run_analysis, daemon=True)
        thread.start()

    def _run_analysis(self):
        """在后台线程中执行所有分析"""
        video_path = self.current_video
        out_dir = str(self.output_dir)
        results = {}
        analyzers = [
            ("文件完整性", IntegrityAnalyzer),
            ("视频基础信息", VideoInfoAnalyzer),
            ("元数据分析", MetadataAnalyzer),
            ("编码分析", CodecAnalyzer),
            ("时间轴分析", TimelineAnalyzer),
            ("关键帧分析", KeyframeAnalyzer),
            ("ELA 分析", ELAAnalyzer),
            ("压缩分析", CompressionAnalyzer),
            ("噪声分析", NoiseAnalyzer),
            ("光流分析", OpticalFlowAnalyzer),
            ("局部篡改分析", TamperAnalyzer),
            ("AI 生成检测", AIDetectionAnalyzer),
            ("人脸一致性分析", FaceAnalysisAnalyzer),
            ("音频分析", AudioAnalyzer),
        ]
        total = len(analyzers)

        for idx, (name, AnalyzerClass) in enumerate(analyzers):
            try:
                progress = int((idx / total) * 85)
                self.update_progress_signal.emit(progress, f"正在分析: {name}...", name)
                logger.info(f"=== 开始: {name} ===")

                analyzer = AnalyzerClass(video_path, out_dir)
                result = analyzer.run()
                class_name = AnalyzerClass.__name__
                results[class_name] = result
                score = result.score
                logger.info(f"=== 完成: {name} - 评分: {score:.2f} ===")
            except Exception as e:
                logger.error(f"{name} 分析失败: {e}")

        # 风险引擎
        self.update_progress_signal.emit(90, "正在计算综合评分...", "风险引擎")
        logger.info("=== 风险引擎计算中 ===")
        engine = RiskEngine(video_path, out_dir)
        risk_result = engine.calculate(results)

        evidence_id = generate_evidence_id()
        analysis_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        full_result = {
            "evidence_id": evidence_id,
            "analysis_time": analysis_time,
            "video_path": video_path,
            "software_version": "VideoCheck Pro V3.1.2",
            **risk_result,
            "custom_verdict": self.verdict_combo.currentText(),
            "custom_notes": self.verdict_notes.text(),
            "modules": {
                name: res.to_dict()
                for name, res in results.items()
            },
        }

        # 保存 JSON
        self.update_progress_signal.emit(95, "正在保存分析结果...", "")
        json_dir = Path(out_dir) / "json"
        json_dir.mkdir(parents=True, exist_ok=True)
        json_path = json_dir / f"analysis_{Path(video_path).stem}.json"

        json_data = {}
        for name, res in results.items():
            json_data[name] = res.to_dict()
        json_data["summary"] = {
            "evidence_id": evidence_id,
            "analysis_time": analysis_time,
            "authenticity_score": full_result["authenticity_score"],
            "tamper_risk": full_result["tamper_risk"],
            "confidence_level": full_result["confidence_level"],
            "conclusion": full_result["conclusion"],
            "total_anomalies": full_result["total_anomalies"],
        }

        with open(str(json_path), "w", encoding="utf-8") as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2, default=str)
        logger.info(f"JSON 已保存: {json_path}")

        # 生成 PDF
        self.update_progress_signal.emit(97, "正在生成 PDF 报告...", "")
        try:
            pdf_dir = Path(out_dir) / "reports"
            pdf_dir.mkdir(parents=True, exist_ok=True)
            pdf_path = str(pdf_dir / f"鉴定报告_{Path(video_path).stem}.pdf")

            generator = FPDFReportGenerator(video_path, pdf_path, full_result)
            generator.generate()
            self.analysis_results["pdf_path"] = pdf_path
            logger.info(f"PDF 已生成: {pdf_path}")
        except Exception as e:
            logger.error(f"PDF 生成失败: {e}")

        self.analysis_results["full_result"] = full_result
        self.analysis_complete_signal.emit(full_result)

    def _open_report(self):
        """打开生成的报告"""
        pdf_path = self.analysis_results.get("pdf_path", "")
        if pdf_path and Path(pdf_path).exists():
            os.startfile(pdf_path)
        else:
            # 尝试找最近的报告
            pdf_dir = self.output_dir / "reports"
            if pdf_dir.exists():
                pdfs = list(pdf_dir.glob("*.pdf"))
                if pdfs:
                    os.startfile(str(pdfs[-1]))
                else:
                    QMessageBox.warning(self, "未找到", "未找到 PDF 报告文件")
            else:
                QMessageBox.warning(self, "未找到", "未找到 PDF 报告文件")
