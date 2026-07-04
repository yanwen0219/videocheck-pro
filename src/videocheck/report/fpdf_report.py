"""VideoCheck Pro - FPDF2 PDF Report Generator"""
import os, re
from pathlib import Path
from datetime import datetime
from typing import Any, Dict

_FONT_PATH = "C:/Windows/Fonts/simhei.ttf"
_FONT_NAME = "SimHei"
_MARGIN = 20


class FPDFReportGenerator:
    """PDF report generator using fpdf2"""

    def __init__(self, video_path: str, output_path: str, analysis_data: Dict[str, Any]):
        from fpdf import FPDF
        self.video_path = video_path
        self.video_name = Path(video_path).name
        self.output_path = output_path
        self.data = analysis_data
        self.pdf = FPDF()
        self.pdf.set_auto_page_break(auto=True, margin=20)
        self.pdf.add_font("SimHei", "", "C:/Windows/Fonts/simhei.ttf", uni=True)

    def generate(self) -> str:
        pdf = self.pdf
        pdf.add_page()
        self._build_cover()
        for title, module_key in [
            ("视频基础信息", "VideoInfoAnalyzer"),
            ("文件哈希校验", "IntegrityAnalyzer"),
            ("Metadata 元数据分析", "MetadataAnalyzer"),
            ("编码参数分析", "CodecAnalyzer"),
            ("时间轴分析", "TimelineAnalyzer"),
            ("关键帧分析", "KeyframeAnalyzer"),
            ("ELA 误差分析", "ELAAnalyzer"),
            ("压缩分析", "CompressionAnalyzer"),
            ("噪声分析", "NoiseAnalyzer"),
            ("光流分析", "OpticalFlowAnalyzer"),
            ("局部篡改分析", "TamperAnalyzer"),
            ("AI 生成检测", "AIDetectionAnalyzer"),
            ("人脸一致性分析", "FaceAnalysisAnalyzer"),
            ("音频取证分析", "AudioAnalyzer"),
        ]:
            self._add_module_section(title, module_key)
        pdf.add_page(); self._build_charts()
        pdf.add_page(); self._build_frames()
        pdf.add_page(); self._build_risk_summary()
        pdf.add_page(); self._build_conclusion()
        pdf.output(self.output_path)
        return self.output_path

    def _build_cover(self):
        pdf = self.pdf; pdf.ln(50)
        pdf.set_font("SimHei", "", 28); pdf.cell(0, 15, "VideoCheck Pro", ln=1, align="C")
        pdf.set_font("SimHei", "", 16); pdf.cell(0, 10, "数字视频真实性鉴定报告", ln=1, align="C"); pdf.ln(15)
        eid = self.data.get("evidence_id", "N/A")
        at = self.data.get("analysis_time", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        sc = self.data.get("authenticity_score", 0)
        lv = self.data.get("confidence_level", "N/A")
        for label, value in [
            ("鉴定对象", self.video_name),
            ("报告编号", eid),
            ("生成时间", at),
            ("软件版本", "VideoCheck Pro V3.1.2"),
            ("真实性评分", f"{sc:.2f}%"),
            ("篡改风险", f"{100-sc:.2f}%"),
            ("可信等级", lv),
        ]:
            pdf.set_fill_color(240, 244, 248)
            pdf.set_font("SimHei", "", 11)
            pdf.cell(50, 8, f"  {label}", border=1, fill=True)
            pdf.set_font("SimHei", "", 11)
            pdf.cell(0, 8, f"  {value}", border=1, ln=1)

    def _add_module_section(self, title: str, module_key: str):
        pdf = self.pdf
        m = self.data.get("modules", {}).get(module_key, {})
        s = m.get("score", 0); rl = m.get("risk_level", "")
        dt = m.get("details", {}); an = m.get("anomalies", [])
        pdf.set_font("SimHei", "", 16); pdf.set_text_color(26, 58, 92)
        pdf.cell(0, 10, title, ln=1); pdf.ln(3)
        pdf.set_font("SimHei", "", 10); pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 7, f"评分: {s:.1f}/100  风险等级: {rl}", ln=1)
        self._draw_score_bar(s)
        if dt and isinstance(dt, dict):
            pdf.set_font("SimHei", "", 9)
            for k, v in list(dt.items())[:8]:
                lb = str(k).replace("_", " ").title()
                vl = str(v)[:50] if v else "N/A"
                pdf.set_fill_color(245, 247, 250)
                pdf.cell(70, 6, f"  {lb}", border=1, fill=True)
                pdf.cell(0, 6, f"  {vl}", border=1, ln=1)
        if an:
            pdf.set_font("SimHei", "", 9); pdf.set_text_color(192, 57, 43)
            for a in an:
                d = a.get("description", ""); sv = a.get("severity", "info")
                pdf.cell(0, 6, f"  [{sv.upper()}] {d}", ln=1)
            pdf.set_text_color(0, 0, 0)

    def _draw_score_bar(self, score: float, mx: float = 100.0):
        pdf = self.pdf; r = max(0, min(score / mx, 1.0)); bw, bh = 140, 6
        if score >= 80: c = (45, 138, 45, 168, 230, 168)
        elif score >= 60: c = (232, 168, 48, 245, 217, 155)
        else: c = (192, 57, 43, 245, 183, 177)
        x, y = pdf.get_x(), pdf.get_y()
        pdf.set_fill_color(c[3], c[4], c[5]); pdf.rect(x, y, bw, bh, style="F")
        pdf.set_fill_color(c[0], c[1], c[2]); pdf.rect(x, y, bw * r, bh, style="F")
        pdf.set_fill_color(0, 0, 0); pdf.ln(bh + 3)

    def _build_charts(self):
        pdf = self.pdf; pdf.set_font("SimHei", "", 16); pdf.set_text_color(26, 58, 92)
        pdf.cell(0, 10, "各模块评分一览", ln=1); pdf.ln(3)
        ms = self.data.get("module_scores", {})
        if not ms: return
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        nms = [k.replace("Analyzer", "") for k in ms.keys()]
        scs = [v.get("score", 0) for v in ms.values()]
        fig, ax = plt.subplots(figsize=(9, 4.5))
        clr = ["#2d8a2d" if s >= 80 else "#e8a830" if s >= 60 else "#c0392b" for s in scs]
        brs = ax.bar(range(len(scs)), scs, color=clr, edgecolor="white")
        ax.set_ylim(0, 105); ax.set_xticks(range(len(scs)))
        ax.set_xticklabels(nms, rotation=45, ha="right", fontsize=7)
        ax.axhline(y=80, color="green", linestyle="--", alpha=0.5)
        for b, s in zip(brs, scs):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, f"{s:.0f}", ha="center", va="bottom", fontsize=7)
        ax.set_title("Module Analysis Scores", fontsize=12)
        plt.tight_layout(); plt.savefig("temp/scores_bar.png", dpi=150, bbox_inches="tight"); plt.close()
        pdf.image("temp/scores_bar.png", x=_MARGIN, w=170)

    def _build_frames(self):
        pdf = self.pdf; pdf.set_font("SimHei", "", 16); pdf.set_text_color(26, 58, 92)
        pdf.cell(0, 10, "视频关键帧截图", ln=1); pdf.ln(3)
        fd = Path("frames")
        if fd.exists():
            for i, fp in enumerate(sorted(fd.glob("*.png"))[:8]):
                try:
                    pdf.image(str(fp), x=_MARGIN + (i % 2) * 90, w=85)
                    if i % 2 == 1: pdf.ln(50)
                except: pass

    def _build_risk_summary(self):
        pdf = self.pdf; pdf.set_font("SimHei", "", 16); pdf.set_text_color(26, 58, 92)
        pdf.cell(0, 10, "综合风险评分", ln=1); pdf.ln(5)
        sc = self.data.get("authenticity_score", 0)
        rk = self.data.get("tamper_risk", 0)
        lv = self.data.get("confidence_level", "N/A")
        for lb, vl in [("真实性评分", f"{sc:.2f}%"), ("篡改风险", f"{rk:.2f}%"), ("可信等级", lv)]:
            pdf.set_fill_color(240, 244, 248); pdf.set_font("SimHei", "", 14)
            pdf.cell(50, 10, f"  {lb}", border=1, fill=True); pdf.set_font("SimHei", "", 14)
            pdf.cell(50, 10, f"  {vl}", border=1, ln=1)
        ms = self.data.get("module_scores", {})
        if not ms: return
        pdf.ln(5); pdf.set_font("SimHei", "", 9); pdf.set_fill_color(26, 58, 92); pdf.set_text_color(255, 255, 255)
        pdf.cell(55, 7, "  模块", border=1, fill=True)
        pdf.cell(25, 7, "  评分", border=1, fill=True)
        pdf.cell(35, 7, "  风险等级", border=1, fill=True)
        pdf.cell(25, 7, "  权重", border=1, fill=True, ln=1)
        pdf.set_text_color(0, 0, 0); pdf.set_font("SimHei", "", 8)
        for k, v in ms.items():
            sn = k.replace("Analyzer", ""); sc = v.get("score", 0)
            rl = v.get("risk_level", ""); wt = v.get("weight", 0)
            pdf.cell(55, 6, f"  {sn}", border=1); pdf.cell(25, 6, f"  {sc:.1f}", border=1)
            pdf.cell(35, 6, f"  {rl}", border=1); pdf.cell(25, 6, f"  {wt*100:.0f}%", border=1, ln=1)

    def _build_conclusion(self):
        pdf = self.pdf
        cv = self.data.get("custom_verdict", ""); cn = self.data.get("custom_notes", "")
        bc = self.data.get("conclusion", "")
        pdf.set_font("SimHei", "", 16); pdf.set_text_color(26, 58, 92)
        pdf.cell(0, 10, "鉴定结论", ln=1); pdf.ln(5)
        if cv and cv != "请选择":
            vm = {"已篡改": "经多模块全面分析，该视频存在明显篡改痕迹，不建议作为有效证据。",
                  "未篡改": "经多模块全面分析，该视频整体真实可信，未检测到明显篡改痕迹。",
                  "无法判断": "经多模块全面分析，当前数据无法明确判断该视频是否经过篡改。",
                  "需进一步分析": "经初步分析，该视频存在值得关注的异常，建议结合原始材料进一步分析。"}
            for vk, vt in vm.items():
                if vk in cv: bc = vt; break
            if cn: bc += " 备注：" + cn
        pdf.set_font("SimHei", "", 12); pdf.set_fill_color(232, 240, 254)
        pdf.multi_cell(0, 7, bc, fill=True); pdf.ln(5)
        if cv and cv != "请选择":
            pdf.set_font("SimHei", "", 10); pdf.set_text_color(80, 80, 80)
            pdf.cell(0, 7, f"您的判断：{cv}", ln=1)
            if cn: pdf.cell(0, 7, f"备注：{cn}", ln=1)
        sp = Path("C:/Users/14710/Desktop/红章文件.png")
        if sp.exists():
            try:
                from PIL import Image as PILImage
                img = PILImage.open(str(sp)); img.thumbnail((120, 120), PILImage.LANCZOS)
                t = Path("temp/stamp_resized.png"); t.parent.mkdir(parents=True, exist_ok=True)
                img.save(str(t), "PNG"); pdf.image(str(t), x=150, w=30)
            except: pass
        pdf.set_font("SimHei", "", 8); pdf.set_text_color(150, 150, 150)
        pdf.cell(0, 5, "鉴定人：VideoCheck Pro V3.1.2 (自动生成)", ln=1)
        pdf.cell(0, 5, f"鉴定时间：{self.data.get('analysis_time', 'N/A')}", ln=1)
        pdf.cell(0, 5, f"证据编号：{self.data.get('evidence_id', 'N/A')}", ln=1)
