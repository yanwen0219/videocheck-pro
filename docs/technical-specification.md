# VideoCheck Pro 技术规格书

> **文档版本:** V1.0 | **更新日期:** 2026-07-01

---

## 1. 概述

VideoCheck Pro 是一款基于 Python 的专业数字视频取证分析系统。系统通过对视频文件进行多维度技术分析，识别经过编辑、篡改、重编码、AI生成、DeepFake等处理的异常视频，并输出司法鉴定级别的 PDF 报告。

### 1.1 设计目标

- 构建专业级、可扩展的数字视频取证平台
- 实现基于证据链的多维度真实性分析
- 提供可视化、可追溯的分析报告
- 支持插件化扩展，预留深度学习和云端检测接口

---

## 2. 技术架构

### 2.1 分层架构

| 层级 | 组件 | 职责 |
|------|------|------|
| 表现层 | PySide6 GUI | 用户交互、文件拖拽、实时反馈 |
| 业务层 | 14个分析器 + 风险引擎 | 多维度分析、加权评分 |
| 数据层 | AnalysisResult / ComprehensiveResult | 分析结果模型 |
| 输出层 | PDFReportGenerator | PDF报告生成 |
| 工具层 | FFmpegHelper / Logger / Helpers | 基础设施 |

### 2.2 模块间依赖关系

```
GUI → Analyzers → Utils(FFmpeg, Helpers)
   → Report(ReportLab)
   → Models(Data Classes)
Analyzers → Utils(FFmpeg, Helpers)
RiskEngine → Analyzers(Results)
Analyzers → base.py(ABC)
```

---

## 3. 检测模块规格

### 3.1 Analyzer 基类

```python
class Analyzer(ABC):
    def __init__(self, video_path: str, output_dir: str = ".")
    def analyze(self) -> AnalysisResult  # 抽象方法
    def run(self) -> AnalysisResult       # 模板方法(含计时/异常处理)
```

### 3.2 AnalysisResult 数据类

| 字段 | 类型 | 说明 |
|------|------|------|
| module_name | str | 模块名称 |
| status | str | pending/running/completed/error |
| score | float | 真实性评分(0-100) |
| risk_level | RiskLevel | 风险等级枚举 |
| risk_score | float | 篡改风险(0-100) |
| weight | float | 综合评分权重 |
| details | Dict | 详细分析数据 |
| anomalies | List[Dict] | 异常记录列表 |
| evidence | List[AnalysisEvidence] | 证据链 |
| execution_time | float | 执行耗时(秒) |

### 3.3 风险等级定义

| 等级 | 评分区间 | 含义 |
|------|---------|------|
| NONE | >= 95 | 无风险 |
| LOW | 80-94 | 低风险 |
| MEDIUM | 60-79 | 中风险 |
| HIGH | 30-59 | 高风险 |
| CRITICAL | < 30 | 严重风险 |

### 3.4 综合评分模型

```python
综合真实性评分 = Σ(模块评分 × 模块权重) / Σ(模块权重)

模块权重配置:
- AI生成检测:    20%
- 压缩分析:      15%
- 编码分析:      10%
- 时间轴分析:    10%
- ELA分析:       10%
- 噪声分析:      10%
- 光流分析:      10%
- 局部篡改分析:  10%
- 音频取证:      10%
- 文件完整性:     5%
- 视频基础信息:   5%
- 元数据分析:     5%
- 关键帧分析:     5%
- 人脸一致性:    10%
```

---

## 4. 技术约束

### 4.1 性能要求

- 单视频分析响应时间: 取决于视频长度和分辨率
- 采样策略: 所有模块使用 `max(1, total // N)` 采样
- 帧处理前统一缩放至 256x256 或 320x180

### 4.2 兼容性

| 格式 | 支持 |
|------|------|
| 视频格式 | MP4, MOV, AVI, MKV, FLV, WMV, MPEG, M4V |
| 编码格式 | H.264, H.265/HEVC, VP9, AV1 |
| 操作系统 | Windows 10/11, macOS, Linux |
| Python版本 | 3.12+ |

### 4.3 依赖要求

ffmpeg/ffprobe 需要在系统 PATH 中可用。

---

## 5. 安全与隐私

- 所有分析在本地完成，不上传视频数据
- JSON 和 PDF 输出仅存储在本地
- 不收集任何用户信息或分析数据
- 支持导出去标识化分析结果
