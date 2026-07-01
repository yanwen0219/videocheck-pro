# VideoCheck Pro 架构文档

> **文档版本:** V1.0 | **更新日期:** 2026-07-01

---

## 1. 整体架构

### 1.1 架构概览

VideoCheck Pro 采用分层 + 插件化的架构设计，核心原则：

- **高内聚低耦合**：每个分析模块独立运行
- **插件化设计**：新模块只需继承 Analyzer 基类
- **证据链驱动**：每个结论可追溯到原始数据和算法
- **单向依赖**：各层之间不允许反向引用

### 1.2 模块通信

```
用户操作 → Signal/Slot(线程安全) → 分析器.run()
                                          ↓
分析器.analyze() → FFmpegHelper / OpenCV
                                          ↓
AnalysisResult (包含证据链) → 风险引擎
                                          ↓
ComprehensiveResult → PDFReportGenerator
                   → JSON 输出
```

---

## 2. 核心模块详解

### 2.1 Analyzer 基类 (base.py)

**设计模式：** 模板方法模式

```python
class Analyzer(ABC):
    def run(self):              # 模板方法
        self.result = self.analyze()  # 子类实现
```

- `run()` 负责计时和异常处理
- `analyze()` 是抽象方法，由子类实现具体分析逻辑
- `_evidence()` 创建证据链条目
- `_add_anomaly()` 添加异常记录

### 2.2 风险引擎 (risk_engine.py)

**设计模式：** 策略模式

```python
class RiskEngine:
    def calculate(self, results: Dict[str, AnalysisResult]):
        # 加权计算综合评分
        # 确定可信等级
        # 生成鉴定结论
```

- 权重在 `DEFAULT_WEIGHTS` 中配置
- 各模块可动态调整权重
- 综合评分 = Σ(score × weight) / Σ(weight)

### 2.3 PDF 报告生成器 (pdf_generator.py)

**设计模式：** Builder 模式

- `generate()` 按固定顺序调用 19 个章节构建方法
- 每个章节独立生成 (`_build_*`)
- 支持中文字体 (SimSun/SimHei/Microsoft YaHei)
- 司法鉴定蓝白风格

---

## 3. 数据处理流

### 3.1 分析流程

```
视频文件 → 视频加载器 → 14个分析器并行 → 风险引擎
                                          ↓
                                   综合评分 + 异常汇总
                                          ↓
                              ┌──────────────────────┐
                              │  JSON 输出 (machine)  │
                              │  PDF 报告 (human)     │
                              └──────────────────────┘
```

### 3.2 数据类型转换

```
视频文件 → OpenCV Mat / FFprobe JSON → 分析器内部计算
    → AnalysisResult (dataclass) → to_dict() → dict
    → 风险引擎 → ComprehensiveResult → JSON / PDF
```

---

## 4. 线程安全设计

- GUI 主线程：接收用户输入，显示结果
- 后台线程：执行分析任务（_run_analysis）
- 通信方式：Qt Signal/Slot（线程安全）
- 保护措施：分析期间禁用操作按钮

---

## 5. 扩展机制

### 5.1 添加新分析模块

1. 创建文件 `analyzers/new_module.py`
2. 继承 `Analyzer` 基类
3. 实现 `name` 属性和 `analyze()` 方法
4. 在 `analyzers/__init__.py` 中注册
5. 在 `risk_engine.py` 中添加权重

### 5.2 预留扩展点

| 扩展方向 | 当前状态 | 接口预留 |
|---------|---------|---------|
| 深度学习模型 | 特征分析替代 | ai_detection.py 中模型加载接口 |
| GPU 加速 | 未启用 | OpenCV CUDA 支持 |
| REST API | 未实现 | ComprehensiveResult JSON 输出 |
| 数据库 | 未实现 | 案件管理系统接口 |
| 电子签章 | 未实现 | PDF 数字签名留空区域 |
