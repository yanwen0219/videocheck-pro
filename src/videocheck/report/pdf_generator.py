"""
VideoCheck Pro - PDF 报告生成器
使用 ReportLab 生成专业司法鉴定风格的 PDF 报告
"""

import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm, inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
    PageBreak, ListFlowable, ListItem, KeepTogether, HRFlowable
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Rect, String, Line
from reportlab.graphics import renderPDF

# 尝试注册中文字体
_FONT_NAME = "STSong-Light"
_FONT_BOLD = "STSong-Light"

# Try built-in CID font first (best CJK support)
try:
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
except Exception:
    # Fallback: try Windows TrueType fonts
    try:
        pdfmetrics.registerFont(TTFont("SimSun", "C:/Windows/Fonts/simsun.ttc", 0))
        _FONT_NAME = "SimSun"
        _FONT_BOLD = "SimSun"
    except Exception:
        pass


class PDFReportGenerator:
    """PDF 鉴定报告生成器"""

    def __init__(self, video_path: str, output_path: str,
                 analysis_data: Dict[str, Any]):
        self.video_path = video_path
        self.video_name = Path(video_path).name
        self.output_path = output_path
        self.data = analysis_data
        self.output_dir = Path(self.output_path).parent
        self._create_output_dirs()
        self.styles = getSampleStyleSheet()



        self._setup_styles()

    def _setup_styles(self):
        """设置自定义样式"""
        self.styles.add(ParagraphStyle(
            "CoverTitle", fontName=_FONT_NAME, parent=self.styles["Title"],
            fontSize=28, leading=36, textColor=colors.HexColor("#1a3a5c"),
            spaceAfter=20, alignment=TA_CENTER
        ))
        self.styles.add(ParagraphStyle(
            "CoverSubtitle", fontName=_FONT_NAME, parent=self.styles["Normal"],
            fontSize=14, leading=20, textColor=colors.HexColor("#4a6a8c"),
            spaceAfter=10, alignment=TA_CENTER
        ))
        self.styles.add(ParagraphStyle(
            "ChapterTitle", fontName=_FONT_NAME, parent=self.styles["Heading1"],
            fontSize=18, leading=24, textColor=colors.HexColor("#1a3a5c"),
            spaceBefore=20, spaceAfter=12,
            borderWidth=0, borderPadding=0,
        ))
        self.styles.add(ParagraphStyle(
            "SectionTitle", fontName=_FONT_NAME, parent=self.styles["Heading2"],
            fontSize=14, leading=18, textColor=colors.HexColor("#2a5a8c"),
            spaceBefore=12, spaceAfter=8,
        ))
        self.styles.add(ParagraphStyle(
            "BodyCN", fontName=_FONT_NAME, parent=self.styles["Normal"],
            fontSize=10, leading=16, spaceAfter=6,
            alignment=TA_JUSTIFY,
        ))
        self.styles.add(ParagraphStyle(
            "RiskHigh", fontName=_FONT_NAME, parent=self.styles["Normal"],
            fontSize=10, leading=16, textColor=colors.red,
        ))
        self.styles.add(ParagraphStyle(
            "RiskLow", fontName=_FONT_NAME, parent=self.styles["Normal"],
            fontSize=10, leading=16, textColor=colors.HexColor("#2d8a2d"),
        ))
        self.styles.add(ParagraphStyle(
            "Info", fontName=_FONT_NAME, parent=self.styles["Normal"],
            fontSize=9, leading=13, textColor=colors.HexColor("#666666"),
        ))



    def _make_score_bar(self, score: float, max_score: float = 100.0) -> Table:
        """???????"""
        ratio = max(0, min(score / max_score, 1.0))
        bar_width = 14 * cm
        bar_height = 0.6 * cm
        if score >= 80:
            bar_color = colors.HexColor("#2d8a2d")
            bg_color = colors.HexColor("#a8e6a8")
        elif score >= 60:
            bar_color = colors.HexColor("#e8a830")
            bg_color = colors.HexColor("#f5d99b")
        else:
            bar_color = colors.HexColor("#c0392b")
            bg_color = colors.HexColor("#f5b7b1")
        bar = Table(
            [["", ""]],
            colWidths=[bar_width * ratio, bar_width * (1 - ratio)],
            rowHeights=[bar_height],
        )
        bar.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), bar_color),
            ("BACKGROUND", (1, 0), (1, 0), bg_color),
            ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ]))
        return bar

    def _make_module_summary_table(self, module_name: str, details: dict, score: float) -> Table:
        """?????????"""
        items = []
        for k, v in list(details.items())[:8]:
            label = str(k).replace("_", " ").title()
            value = str(v)[:40] if v else "N/A"
            items.append([label, value])
        if items:
            t = Table(items, colWidths=[5 * cm, 10 * cm])
            t.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1a3a5c")),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e0e0e0")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f5f7fa")),
            ]))
            return t
        return None

    def _add_module_section(self, story, title: str, module_key: str, section_num: str):
        """??????????? + ??? + ??? + ???"""
        module = self.data.get("modules", {}).get(module_key, {})
        score = module.get("score", 0) if isinstance(module, dict) else 100
        details = module.get("details", {}) if isinstance(module, dict) else {}
        anomalies = module.get("anomalies", []) if isinstance(module, dict) else []
        risk_level = module.get("risk_level", "??") if isinstance(module, dict) else "??"

        story.append(Paragraph(section_num + " " + title, self.styles["ChapterTitle"]))
        story.append(Spacer(1, 0.2 * cm))

        # Score bar
        story.append(Paragraph(f"??: {score:.1f}/100  ????: {risk_level}", self.styles["BodyCN"]))
        story.append(self._make_score_bar(score))
        story.append(Spacer(1, 0.2 * cm))

        # Data table
        if details and isinstance(details, dict):
            table = self._make_module_summary_table(title, details, score)
            if table:
                story.append(table)
                story.append(Spacer(1, 0.2 * cm))

        # Anomalies
        if anomalies:
            story.append(Paragraph("????:", self.styles["SectionTitle"]))
            for a in anomalies:
                desc = a.get("description", "")
                sev = a.get("severity", "info")
                style = self.styles["RiskHigh"] if sev in ("critical", "high") else self.styles["BodyCN"]
                story.append(Paragraph(f"  - [{sev.upper()}] {desc}", style))

        story.append(Spacer(1, 0.3 * cm))

    def _create_output_dirs(self) -> None:
        """?????????"""
        dirs = ["reports", "images", "frames", "heatmap", "json", "logs", "temp"]
        for d in dirs:
            (self.output_dir / d).mkdir(parents=True, exist_ok=True)

    def generate(self) -> str:
        """生成完整的 PDF 报告"""
        doc = SimpleDocTemplate(
            self.output_path, pagesize=A4,
            topMargin=2*cm, bottomMargin=2*cm,
            leftMargin=2.5*cm, rightMargin=2.5*cm,
        )
        story = []
        self._build_cover(story)
        story.append(PageBreak())
        self._build_toc(story)
        story.append(PageBreak())
        self._add_module_section(story, "一、视频基础信息", "VideoInfoAnalyzer", "")
        story.append(PageBreak())
        self._add_module_section(story, "二、文件哈希校验", "IntegrityAnalyzer", "")
        story.append(PageBreak())
        self._add_module_section(story, "三、Metadata 元数据分析", "MetadataAnalyzer", "")
        story.append(PageBreak())
        self._add_module_section(story, "四、编码参数分析", "CodecAnalyzer", "")
        self._add_module_section(story, "五、时间轴分析", "TimelineAnalyzer", "")
        story.append(PageBreak())
        self._add_module_section(story, "六、关键帧分析", "KeyframeAnalyzer", "")
        self._add_module_section(story, "七、ELA 误差分析", "ELAAnalyzer", "")
        story.append(PageBreak())
        self._add_module_section(story, "八、压缩分析", "CompressionAnalyzer", "")
        self._add_module_section(story, "九、噪声分析", "NoiseAnalyzer", "")
        story.append(PageBreak())
        self._add_module_section(story, "十、光流分析", "OpticalFlowAnalyzer", "")
        self._add_module_section(story, "十一、局部篡改分析", "TamperAnalyzer", "")
        story.append(PageBreak())
        self._add_module_section(story, "十二、AI 生成检测", "AIDetectionAnalyzer", "")
        self._add_module_section(story, "十三、人脸一致性分析", "FaceAnalysisAnalyzer", "")
        story.append(PageBreak())
        self._add_module_section(story, "十四、音频取证分析", "AudioAnalyzer", "")
        story.append(PageBreak())
        charts = self._generate_charts()
        self.embed_charts_in_report(story, charts)
        story.append(PageBreak())
        self._build_risk_summary(story)
        story.append(PageBreak())
        self._build_conclusion(story)
        story.append(PageBreak())
        self._build_appendix(story)
        doc.build(story)
        return self.output_path

    def _add_chapter(self, story, elements: List):
        story.extend(elements)

    def _generate_charts(self) -> dict:
        """生成各类图表并保存为PNG"""
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        charts = {}
        charts_dir = Path(self.output_dir / "images")
        charts_dir.mkdir(parents=True, exist_ok=True)

        # 1. Module scores bar chart
        module_scores = self.data.get("module_scores", {})
        if module_scores:
            names = []
            scores = []
            for k, v in sorted(module_scores.items()):
                short = k.replace("Analyzer", "")
                names.append(short)
                scores.append(v.get("score", 0))
            fig, ax = plt.subplots(figsize=(10, 5))
            colors_list = ['#2d8a2d' if s >= 80 else '#e8a830' if s >= 60 else '#c0392b' for s in scores]
            bars = ax.bar(names, scores, color=colors_list, edgecolor='white', linewidth=0.5)
            ax.set_ylim(0, 105)
            ax.set_ylabel('Score')
            ax.set_title('Module Analysis Scores', fontsize=14, fontweight='bold')
            ax.axhline(y=80, color='green', linestyle='--', alpha=0.5, label='Threshold (80)')
            ax.legend()
            for bar, score in zip(bars, scores):
                ax.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 1,
                        f'{score:.0f}', ha='center', va='bottom', fontsize=8)
            plt.xticks(rotation=45, ha='right', fontsize=8)
            plt.tight_layout()
            chart_path = str(charts_dir / "scores_bar.png")
            plt.savefig(chart_path, dpi=150, bbox_inches='tight')
            plt.close()
            charts['scores_bar'] = chart_path

        # 2. Risk distribution pie chart
        if module_scores:
            risk_counts = {'None': 0, 'Low': 0, 'Medium': 0, 'High': 0, 'Critical': 0}
            for v in module_scores.values():
                rl = v.get('risk_level', '')
                if '无风险' in rl: risk_counts['None'] += 1
                elif '低风险' in rl: risk_counts['Low'] += 1
                elif '中风险' in rl: risk_counts['Medium'] += 1
                elif '高风险' in rl: risk_counts['High'] += 1
                else: risk_counts['Critical'] += 1
            labels = [k for k, v in risk_counts.items() if v > 0]
            sizes = [v for v in risk_counts.values() if v > 0]
            if sizes:
                fig, ax = plt.subplots(figsize=(6, 6))
                pie_colors = ['#2d8a2d', '#e8a830', '#e67e22', '#c0392b', '#7b241c']
                ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90,
                       colors=pie_colors[:len(labels)], wedgeprops={'edgecolor': 'white'})
                ax.set_title('Risk Level Distribution', fontsize=14, fontweight='bold')
                plt.tight_layout()
                chart_path = str(charts_dir / "risk_pie.png")
                plt.savefig(chart_path, dpi=150, bbox_inches='tight')
                plt.close()
                charts['risk_pie'] = chart_path

        # 3. Score trend line chart
        if module_scores:
            names_short = [k.replace('Analyzer', '') for k in module_scores.keys()]
            scores_list = [v.get('score', 0) for v in module_scores.values()]
            if len(scores_list) > 2:
                fig, ax = plt.subplots(figsize=(10, 4))
                x = range(len(scores_list))
                ax.plot(x, scores_list, 'o-', color='#2a5a8c', linewidth=2, markersize=6)
                ax.fill_between(x, scores_list, 80, alpha=0.1, color='green')
                ax.axhline(y=80, color='red', linestyle='--', alpha=0.4, label='Warning Line')
                ax.set_xticks(list(x))
                ax.set_xticklabels(names_short, rotation=45, ha='right', fontsize=7)
                ax.set_ylabel('Score')
                ax.set_title('Score Trend Across Modules', fontsize=14, fontweight='bold')
                ax.legend()
                ax.set_ylim(0, 105)
                plt.tight_layout()
                chart_path = str(charts_dir / "scores_trend.png")
                plt.savefig(chart_path, dpi=150, bbox_inches='tight')
                plt.close()
                charts['scores_trend'] = chart_path

        return charts

    def embed_charts_in_report(self, story, charts: dict):
        """嵌入图表和视频帧到报告"""
        # Score bar chart
        if charts.get("scores_bar"):
            story.append(Spacer(1, 0.5*cm))
            story.append(Paragraph("各模块评分一览", self.styles["ChapterTitle"]))
            img = Image(charts["scores_bar"], width=16*cm, height=8*cm)
            story.append(img)
            story.append(Spacer(1, 0.3*cm))

        # Risk pie chart
        if charts.get("risk_pie"):
            story.append(Spacer(1, 0.5*cm))
            story.append(Paragraph("风险等级分布", self.styles["SectionTitle"]))
            img = Image(charts["risk_pie"], width=10*cm, height=10*cm)
            story.append(img)
            story.append(Spacer(1, 0.3*cm))

        # Score trend
        if charts.get("scores_trend"):
            story.append(Spacer(1, 0.5*cm))
            story.append(Paragraph("评分趋势图", self.styles["SectionTitle"]))
            img = Image(charts["scores_trend"], width=16*cm, height=6*cm)
            story.append(img)

        # Video frames
        frames_dir = self.output_dir / "frames"
        if frames_dir.exists():
            frame_files = sorted(frames_dir.glob("*.png"))
            if frame_files:
                story.append(Spacer(1, 0.5*cm))
                story.append(Paragraph("视频关键帧截图", self.styles["ChapterTitle"]))
                for ff in frame_files[:6]:
                    try:
                        img = Image(str(ff), width=8*cm, height=4.5*cm)
                        story.append(img)
                        story.append(Spacer(1, 0.2*cm))
                    except Exception:
                        pass

        # Red stamp
        stamp_path = Path(r"C:\Users\14710\Desktop\红章文件.png")
        if stamp_path.exists():
            try:
                from PIL import Image as PILImage
                pil_img = PILImage.open(str(stamp_path))
                # Resize stamp to appropriate size
                pil_img.thumbnail((120, 120), PILImage.LANCZOS)
                stamp_out = self.output_dir / "temp" / "stamp_resized.png"
                pil_img.save(str(stamp_out), "PNG")
                story.append(Spacer(1, 1*cm))
                self._add_stamp_to_report(story, str(stamp_out))
            except Exception:
                pass

        story.append(Spacer(1, 1*cm))
        story.append(PageBreak())

    def _add_stamp_to_report(self, story, stamp_path: str):
        """在报告中加勾章"""
        stamp_img = Image(stamp_path, width=3*cm, height=3*cm)
        from reportlab.platypus import Table as RTable
        from reportlab.platypus import TableStyle as RTableStyle
        stamp_table = RTable([[stamp_img]], colWidths=[12*cm], rowHeights=[3.5*cm])
        stamp_table.setStyle(RTableStyle([
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(stamp_table)

    def _build_cover(self, story):
        """封面"""
        story.append(Spacer(1, 5*cm))
        story.append(HRFlowable(width="60%", thickness=2,
                                 color=colors.HexColor("#1a3a5c"),
                                 spaceAfter=20))
        story.append(Paragraph("VideoCheck Pro", self.styles["CoverTitle"]))
        story.append(Paragraph("数字视频真实性鉴定报告", self.styles["CoverSubtitle"]))
        story.append(Spacer(1, 1*cm))
        story.append(HRFlowable(width="60%", thickness=1,
                                 color=colors.HexColor("#4a6a8c"),
                                 spaceAfter=20))
        story.append(Spacer(1, 2*cm))
        info_data = [
            ["鉴定对象", self.video_name],
            ["报告编号", self.data.get("evidence_id", "N/A")],
            ["生成时间", self.data.get("analysis_time", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))],
            ["软件版本", "VideoCheck Pro V3.1.2"],
            ["真实性评分", f"{self.data.get('authenticity_score', 0):.2f}%"],
            ["篡改风险", f"{self.data.get('tamper_risk', 0):.2f}%"],
            ["可信等级", self.data.get("confidence_level", "N/A")],
        ]
        t = Table(info_data, colWidths=[4*cm, 8*cm])
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1a3a5c")),
            ("TEXTCOLOR", (1, 0), (1, -1), colors.HexColor("#333333")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0f4f8")),
        ]))
        story.append(t)

    def _build_toc(self, story):
        """目录"""
        story.append(Paragraph("目  录", self.styles["ChapterTitle"]))
        story.append(Spacer(1, 0.5*cm))
        chapters = [
            "一、视频基础信息", "二、文件哈希校验",
            "三、元数据分析", "四、编码参数分析",
            "五、时间轴分析", "六、关键帧分析",
            "七、ELA 误差分析", "八、压缩分析",
            "九、噪声分析", "十、光流分析",
            "十一、局部篡改分析", "十二、AI 生成检测",
            "十三、人脸一致性分析", "十四、音频取证分析",
            "十五、综合风险评分", "十六、鉴定结论",
            "附录",
        ]
        for i, ch in enumerate(chapters, 1):
            story.append(Paragraph(
                f"{ch}", self.styles["BodyCN"]
            ))
            story.append(Spacer(1, 0.2*cm))

    def _make_info_table(self, data: Dict[str, Any], cols: int = 2) -> Table:
        """生成信息表格"""
        items = []
        for k, v in data.items():
            label = str(k).replace("_", " ").title()
            value = str(v) if v is not None else "N/A"
            items.append([label, value])
        col_w = (17*cm) / cols
        t = Table(items, colWidths=[col_w*0.35, col_w*0.65]* (cols//2) if cols > 2 else [5*cm, 12*cm])
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1a3a5c")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e0e0e0")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f5f7fa")),
        ]))
        return t

    def _build_video_info(self, story):
        """视频基础信息章节"""
        story.append(Paragraph("一、视频基础信息", self.styles["ChapterTitle"]))
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph("本节展示视频文件的基�?�参数，包括分辨率、时长、编码格式等。", self.styles["BodyCN"]))
        story.append(Spacer(1, 0.3*cm))
        vi = self.data.get("modules", {}).get("VideoInfoAnalyzer", {})
        details = vi.get("details", {})
        if details:
            info = {
                "文件名称": details.get("file_name", "N/A"),
                "文件大小": details.get("file_size_formatted", "N/A"),
                "持续时间": details.get("duration_formatted", "N/A"),
                "帧率": f"{details.get('fps', 'N/A')} fps",
                "总帧数": str(details.get("total_frames", "N/A")),
                "分辨率": details.get("resolution", "N/A"),
                "编码格式": details.get("codec", "N/A"),
                "Profile": details.get("profile", "N/A"),
                "码率": details.get("bitrate_formatted", "N/A"),
                "色彩空间": details.get("color_space", "N/A"),
                "容器格式": details.get("container", "N/A"),
                "音频编码": details.get("audio_codec", "N/A"),
            }
            story.append(self._make_info_table(info))
        score = vi.get("score", 0)
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph(
            f"基础信息完整性评分：{score:.2f}/100  " +
            ("(正常)" if score >= 80 else "(异常)"),
            self.styles["BodyCN"]
        ))

    def _build_hash_info(self, story):
        """文件哈希校验章节"""
        story.append(Paragraph("二、文件哈希校验", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节展示视频文件的哈希值，用于确保文件完整性未被破坏。", self.styles["BodyCN"]))
        story.append(Spacer(1, 0.3*cm))
        integrity = self.data.get("modules", {}).get("IntegrityAnalyzer", {})
        details = integrity.get("details", {})
        if details:
            info = {
                "证据编号": details.get("evidence_id", "N/A"),
                "MD5": details.get("md5", "N/A"),
                "SHA1": details.get("sha1", "N/A"),
                "SHA256": details.get("sha256", "N/A"),
                "CRC32": details.get("crc32", "N/A"),
                "创建时间": details.get("create_time", "N/A"),
                "修改时间": details.get("modify_time", "N/A"),
            }
            story.append(self._make_info_table(info))

    def _build_metadata_analysis(self, story):
        """元数据分析章节"""
        story.append(Paragraph("三�?�Metadata 元数据分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节分析视频文件的元数据信息，追溯视频的可能来源和设备。", self.styles["BodyCN"]))
        story.append(Spacer(1, 0.3*cm))
        meta = self.data.get("modules", {}).get("MetadataAnalyzer", {})
        details = meta.get("details", {})
        if details:
            info = {
                "创建时间": details.get("creation_time", "N/A"),
                "编码器": details.get("encoder", "N/A"),
                "编码参数": details.get("encoder_args", "N/A")[:60] if details.get("encoder_args") else "N/A",
                "写入库": details.get("writing_library", "N/A"),
                "封装格式": details.get("muxer", "N/A"),
                "设备型号": details.get("model", "N/A"),
                "设备制造商": details.get("make", "N/A"),
                "软件": details.get("software", "N/A"),
            }
            story.append(self._make_info_table(info))
            story.append(Spacer(1, 0.3*cm))
            source = details.get("source_detected", "未知")
            risk_exp = details.get("risk_explanation", "")
            story.append(Paragraph(f"<b>检测到来源：</b>{source}", self.styles["BodyCN"]))
            story.append(Paragraph(f"<b>风险说明：</b>{risk_exp}", self.styles["BodyCN"]))

    def _build_codec_analysis(self, story):
        """编码分析章节"""
        story.append(Paragraph("四、编码参数分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节分析视频编码参数，检测是否存在重编码、双重压缩等异常。", self.styles["BodyCN"]))
        story.append(Spacer(1, 0.3*cm))
        codec = self.data.get("modules", {}).get("CodecAnalyzer", {})
        details = codec.get("details", {})
        if details:
            info = {
                "编码器": details.get("codec", "N/A"),
                "Profile": details.get("profile", "N/A"),
                "Level": str(details.get("level", "N/A")),
                "像素格式": details.get("pix_fmt", "N/A"),
                "色彩空间": details.get("color_space", "N/A"),
                "B 帧": str(details.get("b_frames", "N/A")),
                "参考帧": str(details.get("refs", "N/A")),
                "CABAC": str(details.get("cabac", "N/A")),
            }
            story.append(self._make_info_table(info))
        self._add_anomalies_for_module(story, "CodecAnalyzer")

    def _build_timeline_analysis(self, story):
        """时间轴分析章节"""
        story.append(Paragraph("五、时间轴分析", self.styles["ChapterTitle"]))
        timeline = self.data.get("modules", {}).get("TimelineAnalyzer", {})
        details = timeline.get("details", {})
        if details:
            info = {
                "检查帧数": str(details.get("frames_checked", "N/A")),
                "估计缺失帧": str(details.get("missing_frames_estimated", "N/A")),
                "估计重复帧": str(details.get("duplicate_frames_estimated", "N/A")),
                "平均帧间隔": f"{details.get('avg_frame_interval_ms', 'N/A')} ms",
            }
            story.append(self._make_info_table(info))
        self._add_anomalies_for_module(story, "TimelineAnalyzer")

    def _build_keyframe_analysis(self, story):
        """关键帧分析章节"""
        story.append(Paragraph("六、关键帧分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节提取并分析视频关键帧，检测 GOP 结构异常。", self.styles["BodyCN"]))
        kf = self.data.get("modules", {}).get("KeyframeAnalyzer", {})
        details = kf.get("details", {})
        if details:
            info = {
                "关键帧数量": str(details.get("total_keyframes", "N/A")),
                "GOP 大小": str(details.get("gop_size", "N/A")),
            }
            story.append(self._make_info_table(info))

    def _build_ela_analysis(self, story):
        """ELA 分析章节"""
        story.append(Paragraph("七、ELA 误差分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("Error Level Analysis：对视频帧重新压缩，分析误差分布。", self.styles["BodyCN"]))
        ela = self.data.get("modules", {}).get("ELAAnalyzer", {})
        details = ela.get("details", {})
        if details:
            info = {
                "分析帧数": str(details.get("frames_analyzed", "N/A")),
                "平均误差": f"{details.get('avg_error', 'N/A')}",
                "最大误差": f"{details.get('max_error', 'N/A')}",
                "异常帧数": str(details.get("error_frames_count", "N/A")),
            }
            story.append(self._make_info_table(info))
            hp = details.get("heatmap_path")
            if hp and Path(hp).exists():
                story.append(Spacer(1, 0.3*cm))
                img = Image(hp, width=14*cm, height=8*cm)
                story.append(img)
        self._add_anomalies_for_module(story, "ELAAnalyzer")

    def _build_compression_analysis(self, story):
        """压缩分析章节"""
        story.append(Paragraph("八、压缩分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节分析视频压缩特征，检测双重压缩、量化异常等。", self.styles["BodyCN"]))
        comp = self.data.get("modules", {}).get("CompressionAnalyzer", {})
        details = comp.get("details", {})
        qp = details.get("qp_stats", {})
        if qp:
            info = {
                "QP 最小值": str(qp.get("min", "N/A")),
                "QP 最大值": str(qp.get("max", "N/A")),
                "QP 平均值": str(qp.get("avg", "N/A")),
                "QP 标准差": str(qp.get("std", "N/A")),
                "QP 采样数": str(qp.get("samples", "N/A")),
            }
            story.append(self._make_info_table(info))
            hp = details.get("heatmap_path")
            if hp and Path(hp).exists():
                story.append(Spacer(1, 0.3*cm))
                story.append(Image(hp, width=14*cm, height=5*cm))
        self._add_anomalies_for_module(story, "CompressionAnalyzer")

    def _build_noise_analysis(self, story):
        """噪声分析章节"""
        story.append(Paragraph("九、噪声分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节分析视频噪声特征，检测局部噪声不一致等篡改痕迹。", self.styles["BodyCN"]))
        noise = self.data.get("modules", {}).get("NoiseAnalyzer", {})
        details = noise.get("details", {})
        ns = details.get("noise_stats", {})
        if ns:
            info = {
                "噪声均值": str(ns.get("mean", "N/A")),
                "噪声标准差": str(ns.get("std", "N/A")),
                "高噪声帧数": str(ns.get("high_noise_frames", "N/A")),
            }
            story.append(self._make_info_table(info))
            story.append(Paragraph(
                f"噪声一致性评分：{details.get('noise_consistency_score', 'N/A')}",
                self.styles["BodyCN"]
            ))
        self._add_anomalies_for_module(story, "NoiseAnalyzer")

    def _build_optical_flow_analysis(self, story):
        """光流分析章节"""
        story.append(Paragraph("十、光流分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节分析视频光流，检测运动连续性和方向异常。", self.styles["BodyCN"]))
        oflow = self.data.get("modules", {}).get("OpticalFlowAnalyzer", {})
        details = oflow.get("details", {})
        ms = details.get("motion_stats", {})
        if ms:
            info = {
                "运动幅度均值": f"{ms.get('mean_magnitude', 'N/A')}",
                "运动幅度标准差": f"{ms.get('std_magnitude', 'N/A')}",
                "运动异常帧数": str(ms.get("motion_anomalies", "N/A")),
            }
            story.append(self._make_info_table(info))
            hp = details.get("heatmap_path")
            if hp and Path(hp).exists():
                story.append(Spacer(1, 0.3*cm))
                story.append(Image(hp, width=14*cm, height=8*cm))
        self._add_anomalies_for_module(story, "OpticalFlowAnalyzer")

    def _build_tamper_analysis(self, story):
        """局部篡改分析"""
        story.append(Paragraph("十一、局部篡改分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节检测视频中的局部篡改痕迹，如 Copy-Move、区域克隆等。", self.styles["BodyCN"]))
        tamper = self.data.get("modules", {}).get("TamperAnalyzer", {})
        details = tamper.get("details", {})
        story.append(Paragraph(
            f"分析帧数：{details.get('frames_analyzed', 'N/A')}  " +
            f"可疑区域：{details.get('suspicious_count', 'N/A')} 处", self.styles["BodyCN"]
        ))
        hp = details.get("heatmap_path")
        if hp and Path(hp).exists():
            story.append(Spacer(1, 0.3*cm))
            story.append(Image(hp, width=14*cm, height=5*cm))
        self._add_anomalies_for_module(story, "TamperAnalyzer")

    def _build_ai_analysis(self, story):
        """AI 生成检测"""
        story.append(Paragraph("十二、AI 生成检测", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节通过特征分析和深度学习模型检测 AI 生成/DeepFake 痕迹。", self.styles["BodyCN"]))
        ai = self.data.get("modules", {}).get("AIDetectionAnalyzer", {})
        details = ai.get("details", {})
        fa = details.get("feature_analysis", {})
        if fa:
            info = {
                "模糊度均值": f"{fa.get('blur_mean', 'N/A')}",
                "模糊度标准差": f"{fa.get('blur_std', 'N/A')}",
                "色彩方差": f"{fa.get('color_variance', 'N/A')}",
                "帧异常比例": f"{fa.get('frame_anomaly_ratio', 'N/A')}",
            }
            story.append(self._make_info_table(info))
        indicators = details.get("deepfake_indicators", [])
        if indicators:
            story.append(Spacer(1, 0.3*cm))
            story.append(Paragraph("DeepFake 指标：", self.styles["SectionTitle"]))
            for ind in indicators:
                story.append(Paragraph(f"  - {ind}", self.styles["RiskHigh"]))
        self._add_anomalies_for_module(story, "AIDetectionAnalyzer")

    def _build_face_analysis(self, story):
        """人脸一致性分析"""
        story.append(Paragraph("十三、人脸一致性分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节分析视频中面部特征的一致性，检测人脸合成痕迹。", self.styles["BodyCN"]))
        face = self.data.get("modules", {}).get("FaceAnalysisAnalyzer", {})
        details = face.get("details", {})
        if details:
            info = {
                "含人脸帧数": str(details.get("faces_detected", "N/A")),
                "人脸质量均值": f"{details.get('face_quality_avg', 'N/A')}",
                "眼部细节分数": f"{details.get('eye_detail_score', 'N/A')}",
                "嘴部细节分数": f"{details.get('mouth_detail_score', 'N/A')}",
            }
            story.append(self._make_info_table(info))
        self._add_anomalies_for_module(story, "FaceAnalysisAnalyzer")

    def _build_audio_analysis(self, story):
        """音频取证分析"""
        story.append(Paragraph("十四、音频取证分析", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节分析音频流，检测剪切、重编码等篡改痕迹。", self.styles["BodyCN"]))
        audio = self.data.get("modules", {}).get("AudioAnalyzer", {})
        details = audio.get("details", {})
        if details:
            if not details.get("has_audio", True):
                story.append(Paragraph("该视频不含音频流。", self.styles["BodyCN"]))
            else:
                info = {
                    "采样率": f"{details.get('sample_rate', 'N/A')} Hz",
                    "音频编码": details.get("audio_codec", "N/A"),
                    "码率": f"{details.get('bitrate', 'N/A')} bps" if details.get("bitrate") else "N/A",
                    "声道": str(details.get("channels", "N/A")),
                    "静音段": str(details.get("silent_segments", "N/A")),
                    "潜在剪切点": str(details.get("estimated_cut_points", "N/A")),
                }
                story.append(self._make_info_table(info))
        self._add_anomalies_for_module(story, "AudioAnalyzer")

    def _build_risk_summary(self, story):
        """综合风险评分"""
        story.append(Paragraph("十五、综合风险评分", self.styles["ChapterTitle"]))
        story.append(Paragraph("本节对所有分析模块进行加权评分，给出综合鉴定结论。", self.styles["BodyCN"]))
        story.append(Spacer(1, 0.3*cm))
        # 总体评分
        score = self.data.get("authenticity_score", 0)
        risk = self.data.get("tamper_risk", 0)
        level = self.data.get("confidence_level", "N/A")
        summary = [
            ["真实性评分", f"{score:.2f}%"],
            ["篡改风险", f"{risk:.2f}%"],
            ["可信等级", level],
        ]
        t = Table(summary, colWidths=[5*cm, 5*cm])
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
            ("FONTSIZE", (0, 0), (-1, -1), 14),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1a3a5c")),
            ("TEXTCOLOR", (1, 0), (1, -1), colors.HexColor("#2a5a8c")),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#1a3a5c")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0f4f8")),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.5*cm))

        # 各模块评分
        story.append(Paragraph("各模块评分明细：", self.styles["SectionTitle"]))
        module_scores = self.data.get("module_scores", {})
        mod_data = [["模块", "评分", "风险等级", "权重"]]
        for m_name, m_info in module_scores.items():
            mod_data.append([
                m_name, f"{m_info.get('score', 0):.1f}",
                m_info.get("risk_level", "N/A"), f"{m_info.get('weight', 0)*100:.0f}%"
            ])
        if len(mod_data) > 1:
            t2 = Table(mod_data, colWidths=[4*cm, 3*cm, 4*cm, 3*cm])
            t2.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e0e0e0")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3a5c")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ]))
            story.append(t2)

        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph(
            f"综合异常总数：{self.data.get('total_anomalies', 0)} 项",
            self.styles["BodyCN"]
        ))

    def _build_conclusion(self, story):
        """????"""
        # Custom verdict from user
        custom_verdict = self.data.get("custom_verdict", "")
        custom_notes = self.data.get("custom_notes", "")
        base_conclusion = self.data.get("conclusion", "")
        
        # If user selected a custom verdict, override the conclusion
        if custom_verdict and custom_verdict != "请选择":
            verdict_map = {
                "已篡改": "经多模块全面分析，该视频存在明显篡改痕迹，不建议作为有效证据。",
                "未篡改": "经多模块全面分析，该视频整体真实可信，未检测到明显篡改痕迹。",
                "无法判断": "经多模块全面分析，当前数据无法明确判断该视频是否经过篡改。",
                "需进一步分析": "经初步分析，该视频存在值得关注的异常，建议结合原始材料进一步分析。",
            }
            for verdict_key, conclusion_text in verdict_map.items():
                if verdict_key in custom_verdict:
                    base_conclusion = conclusion_text
                    break
            if custom_notes:
                base_conclusion += " \u5907\u6ce8\uff1a" + custom_notes
        if custom_verdict and custom_verdict != "???":
            story.append(Paragraph("????", self.styles["ChapterTitle"]))
            story.append(Spacer(1, 0.3 * cm))
            verdict_style = ParagraphStyle(
                "Verdict", fontName=_FONT_NAME, parent=self.styles["BodyCN"],
                fontSize=14, leading=22, textColor=colors.HexColor("#1a3a5c"),
                backColor=colors.HexColor("#e8f0fe"),
                borderPadding=10,
            )
            story.append(Paragraph(f"<b>?????{custom_verdict}</b>", verdict_style))
            if custom_notes:
                story.append(Spacer(1, 0.2 * cm))
                story.append(Paragraph(f"?????{custom_notes}", self.styles["BodyCN"]))
            story.append(Spacer(1, 0.5 * cm))
        

        """鉴定结论"""
        story.append(Paragraph("十六、鉴定结论", self.styles["ChapterTitle"]))
        conclusion = self.data.get("conclusion", "")
        story.append(Spacer(1, 0.5*cm))
        story.append(Paragraph(conclusion, ParagraphStyle(
            "Conclusion", parent=self.styles["BodyCN"],
            fontSize=12, leading=20,
            textColor=colors.HexColor("#1a3a5c"),
            backColor=colors.HexColor("#f5f7fa"),
            borderPadding=12,
        )))
        story.append(Spacer(1, 1*cm))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1, 0.3*cm))
        # 鉴定信息
        story.append(Paragraph(
            f"鉴定人：VideoCheck Pro V3.1.2 (自动生成)", self.styles["Info"]
        ))
        story.append(Paragraph(
            f"鉴定时间：{self.data.get('analysis_time', 'N/A')}", self.styles["Info"]
        ))
        story.append(Paragraph(
            f"证据编号：{self.data.get('evidence_id', 'N/A')}", self.styles["Info"]
        ))
        story.append(Paragraph(
            f"本报告由 VideoCheck Pro 自动生成，数字签名预留区域", self.styles["Info"]
        ))
        story.append(Spacer(1, 1*cm))
        story.append(Paragraph(
            "[数字签名预留区域]            [鉴定机构盖章预留区域]", self.styles["BodyCN"]
        ))

    def _build_appendix(self, story):
        """附录"""
        story.append(Paragraph("附录", self.styles["ChapterTitle"]))
        story.append(Paragraph("附录 A：分析参数说明", self.styles["SectionTitle"]))
        story.append(Paragraph(
            "本报告所有分析均在本地完成，��?有视频数据不会上传至任何外部服务器。" +
            "所有分析模块均采用插件化架构，可单独扩展和更新。", self.styles["BodyCN"]
        ))
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph("附录 B：异常说明", self.styles["SectionTitle"]))
        story.append(Paragraph(
            "- 无风险 (NONE)：���?95分以上，视频真实可信\\n" +
            "- 低风险 (LOW)：80-95分，需关注个别指标\\n" +
            "- 中风险 (MEDIUM)：60-80分，建议进一步分析\\n" +
            "- 高风险 (HIGH)：30-60分，存在明显篡改痕迹\\n" +
            "- 严重风险 (CRITICAL)：30分以下，极可能经过深度篡改", self.styles["BodyCN"]
        ))
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph("附录 C：免责声明", self.styles["SectionTitle"]))
        story.append(Paragraph(
            "本报告仅为技术分析参考，不构成法律鉴定意见。对于鉴定结果的使用，" +
            "请结合实际情况综合判断。", self.styles["BodyCN"]
        ))

    def _add_anomalies_for_module(self, story, module_name: str):
        """在章节末尾添加异常说明"""
        module = self.data.get("modules", {}).get(module_name, {})
        anomalies = module.get("anomalies", [])
        score = module.get("score", 100)
        if anomalies:
            story.append(Spacer(1, 0.2*cm))
            story.append(Paragraph("检测异常：", self.styles["SectionTitle"]))
            for a in anomalies:
                sev = a.get("severity", "info")
                desc = a.get("description", "")
                if sev in ("critical", "high"):
                    style = self.styles["RiskHigh"]
                else:
                    style = self.styles["BodyCN"]
                story.append(Paragraph(f"  - [{sev.upper()}] {desc}", style))
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(
            f"模块评分：{score:.2f}/100" +
            ("  (正常)" if score >= 80 else "  (异常)"),
            self.styles["BodyCN"]
        ))
