# VideoCheck Pro

**专业数字视频真实性鉴定系统** | Professional Digital Video Forensics Analysis System

> **版本:** V3.1.2 | **语言:** Python 3.12+ | **许可证:** MIT

---

## 项目简介

VideoCheck Pro 是一款专业级数字视频取证分析系统，能够对用户上传的视频进行多维度真实性分析。系统采用"多模块分析 + 证据链 + 综合评分"架构，从文件完整性、编码参数、时间轴、噪声、光流、AI生成等多个维度对视频进行全面检测，最终自动生成一份专业司法鉴定风格的 PDF 报告。

**核心定位：** 专业视频取证软件，而非简单的 AI 真假检测工具。所有分析基于真实取证算法，并提供可验证的证据链。

### 核心特性

- :mag_right: **14 大检测模块**：文件完整性、视频基础信息、元数据溯源、编码分析、时间轴分析、关键帧分析、ELA 分析、压缩分析、噪声分析、光流分析、局部篡改检测、AI 生成检测、人脸一致性分析、音频取证
- :clipboard: **综合风险引擎**：加权评分模型，输出真实性评分 + 篡改风险 + 可信等级(A+/A/B+/B/C/D)
- :page_facing_up: **专业 PDF 报告**：ReportLab 生成，20+ 页蓝白司法鉴定风格报告
- :framed_picture: **可视化证据**：ELA 热力图、QP 分布图、光流运动图、篡改标记图等
- :rocket: **插件化架构**：所有模块继承统一基类，可单独扩展
- :desktop_computer: **现代 GUI**：PySide6 深色主题，支持拖拽上传、实时日志、进度反馈

---

## 系统架构

```
VideoCheck Pro
├── GUI (PySide6)
│   ├── 拖拽上传区
│   ├── 视频信息面板
│   ├── 实时日志面板
│   └── 进度反馈面板
├── Video Loader
├── Analyzers (14个模块)
│   ├── Integrity Analyzer      ─ 文件完整性
│   ├── Video Info Analyzer     ─ 视频基础信息
│   ├── Metadata Analyzer       ─ 元数据溯源
│   ├── Codec Analyzer          ─ 编码参数分析
│   ├── Timeline Analyzer       ─ 时间轴分析
│   ├── Keyframe Analyzer       ─ 关键帧分析
│   ├── ELA Analyzer            ─ 误差级别分析
│   ├── Compression Analyzer    ─ 压缩分析
│   ├── Noise Analyzer          ─ 噪声一致性
│   ├── Optical Flow Analyzer   ─ 光流分析
│   ├── Tamper Analyzer         ─ 局部篡改检测
│   ├── AI Detection Analyzer   ─ AI生成检测
│   ├── Face Analysis Analyzer  ─ 人脸一致性
│   └── Audio Analyzer          ─ 音频取证
├── Risk Engine
│   └── 加权评分 → 综合结论
└── PDF Report Generator
    └── ReportLab → 司法鉴定风格PDF
```

---

## 技术栈

| 类别 | 技术 |
|------|------|
| 语言 | Python 3.12+ |
| GUI | PySide6 (Qt for Python) |
| 视频处理 | FFmpeg, FFprobe, OpenCV, MoviePy |
| 图像处理 | OpenCV, NumPy, Pillow, SciPy, scikit-image |
| 机器学习 | PyTorch (预留), ONNX Runtime (预留) |
| 报告生成 | ReportLab, Matplotlib, Pandas |
| 元数据 | FFprobe (内置) |

---

## 安装

### 前置要求

- Python 3.12+
- FFmpeg (需在系统 PATH 中)
- Windows 10/11 (已测试) / macOS / Linux

### 安装步骤

```bash
# 克隆仓库
git clone https://github.com/yourusername/videocheck-pro.git
cd videocheck-pro

# 安装依赖
pip install -r requirements.txt

# 启动系统
python main.py
```

### 验证安装

```bash
python test_import.py
# 应输出: All modules imported successfully!
```

---

## 使用指南

### 快速开始

1. 启动系统：`python main.py`
2. 拖拽视频文件到上传区（支持 MP4, MOV, AVI, MKV, FLV, WMV, MPEG, M4V）
3. 查看视频基础信息
4. 点击「开始检测」按钮
5. 等待所有 14 个模块分析完成
6. 自动生成 PDF 鉴定报告

### 输出文件

| 目录 | 内容 |
|------|------|
| `reports/` | PDF 鉴定报告 |
| `json/` | JSON 结构化分析结果 |
| `frames/` | 提取的关键帧 |
| `heatmap/` | ELA/QP/光流等热力图 |
| `images/` | 分析过程图片 |
| `logs/` | 运行日志 |
| `temp/` | 临时文件(音频提取等) |

---

## 检测模块详解

### 文件完整性分析 (权重: 5%)
计算 MD5, SHA1, SHA256, CRC32 哈希值，验证文件完整性。

### 视频基础信息 (权重: 5%)
提取分辨率、FPS、码率、编码格式、色彩空间等基础参数。

### Metadata 元数据分析 (权重: 5%)
读取 QuickTime Metadata，追溯视频来源（手机、无人机、监控、剪映、Premiere 等）。

### 编码分析 (权重: 10%)
检测 Profile/Level/B帧/GOP 结构异常，识别重编码和双重压缩。

### 时间轴分析 (权重: 10%)
检测缺失帧、重复帧、帧间隔异常，判断删帧/补帧/插帧。

### 关键帧分析 (权重: 5%)
提取所有关键帧，分析 I/P/B 帧分布和 GOP 结构。

### ELA 误差分析 (权重: 10%)
Error Level Analysis：对帧重新压缩，分析误差分布，生成热力图。

### 压缩分析 (权重: 15%)
分析 QP 值分布和 DCT 频域特征，检测双重压缩异常。

### 噪声分析 (权重: 10%)
分析传感器噪声残差和局部噪声一致性，检测拼接/插入区域。

### 光流分析 (权重: 10%)
Farneback 光流法分析运动连续性和方向异常。

### 局部篡改分析 (权重: 10%)
ORB + RANSAC 算法检测 Copy-Move 篡改区域。

### AI 生成检测 (权重: 20%)
模糊度分析、色彩一致性检测、DeepFake 特征识别。

### 人脸一致性分析 (权重: 10%)
Haar 级联检测人脸，分析眼部/嘴部细节和肤色连续性。

### 音频取证 (权重: 10%)
分析采样率、编码器、静音段和剪切点，检测音频剪辑。

---

## 综合评分

| 等级 | 评分范围 | 说明 |
|------|---------|------|
| A+ | >= 95 | 视频真实性极高 |
| A | 90-94 | 整体真实可信 |
| B+ | 80-89 | 少量需关注的异常 |
| B | 70-79 | 存在一定可疑痕迹 |
| C | 60-69 | 多项篡改指标 |
| D | < 60 | 极可能深度伪造 |

---

## 项目结构

```
videocheck-pro/
├── main.py                         # 主入口
├── requirements.txt                # 依赖清单
├── src/videocheck/
│   ├── __init__.py
│   ├── analyzers/                  # 14 个分析模块 + 风险引擎
│   │   ├── base.py                 # 抽象基类
│   │   ├── integrity.py            # 文件完整性
│   │   ├── video_info.py           # 视频信息
│   │   ├── metadata.py             # 元数据
│   │   ├── codec.py                # 编码分析
│   │   ├── timeline.py             # 时间轴
│   │   ├── keyframe.py             # 关键帧
│   │   ├── ela.py                  # ELA
│   │   ├── compression.py          # 压缩分析
│   │   ├── noise.py                # 噪声
│   │   ├── optical_flow.py         # 光流
│   │   ├── tamper.py               # 局部篡改
│   │   ├── ai_detection.py         # AI检测
│   │   ├── face_analysis.py        # 人脸
│   │   ├── audio.py                # 音频
│   │   └── risk_engine.py          # 风险引擎
│   ├── gui/                        # PySide6 GUI
│   │   ├── main_window.py          # 主窗口
│   │   ├── drop_area.py            # 拖拽区
│   │   ├── progress_panel.py       # 进度面板
│   │   ├── log_panel.py            # 日志面板
│   │   └── styles.py               # 深色主题
│   ├── models/
│   │   └── analysis_result.py      # 数据模型
│   ├── report/
│   │   └── pdf_generator.py        # PDF报告生成器
│   └── utils/
│       ├── helpers.py              # 工具函数
│       ├── ffmpeg_helper.py        # FFmpeg封装
│       └── logger.py               # 日志系统
├── docs/                           # 文档
├── reports/                        # PDF输出
├── json/                           # JSON输出
├── logs/                           # 运行日志
└── requirements.txt                # 依赖配置
```

---

## 开发指南

### 添加新的分析模块

1. 在 `analyzers/` 下创建新文件，继承 `Analyzer` 基类：

```python
from .base import Analyzer, AnalysisResult

class MyAnalyzer(Analyzer):
    @property
    def name(self) -> str:
        return "我的分析模块"

    def analyze(self) -> AnalysisResult:
        # 实现分析逻辑
        return self.result
```

2. 在 `analyzers/__init__.py` 中导出
3. 在 `risk_engine.py` 中添加权重配置
4. 在主窗口中的分析列表中注册

---

## 许可证

本项目基于 MIT 许可证开源。详见 [LICENSE](LICENSE) 文件。
