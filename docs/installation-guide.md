# VideoCheck Pro 安装与使用指南

> **文档版本:** V1.0 | **更新日期:** 2026-07-01

---

## 1. 系统要求

### 1.1 硬件要求

| 组件 | 最低配置 | 推荐配置 |
|------|---------|---------|
| CPU | 双核 2.0 GHz | 四核 3.0 GHz+ |
| 内存 | 4 GB | 8 GB+ |
| 存储 | 500 MB 可用空间 | 2 GB+ |
| 显示器 | 1280x720 | 1920x1080+ |

### 1.2 软件要求

- Windows 10/11, macOS 12+, 或 Linux (Ubuntu 22.04+)
- Python 3.12 或更高版本
- FFmpeg (必须安装并加入系统 PATH)

---

## 2. 安装步骤

### 2.1 安装 Python

从 [python.org](https://www.python.org/downloads/) 下载并安装 Python 3.12+。

安装时请勾选 **"Add Python to PATH"**。

验证安装：

```bash
python --version
# Python 3.12.x
```

### 2.2 安装 FFmpeg

**Windows:**

1. 下载 FFmpeg: https://ffmpeg.org/download.html
2. 解压到 `C:\ffmpeg`
3. 将 `C:\ffmpeg\bin` 添加到系统 PATH
4. 验证安装：`ffmpeg -version`

**macOS:**

```bash
brew install ffmpeg
```

**Linux (Ubuntu/Debian):**

```bash
sudo apt update
sudo apt install ffmpeg
```

### 2.3 下载项目

```bash
git clone https://github.com/yourusername/videocheck-pro.git
cd videocheck-pro
```

### 2.4 安装依赖

```bash
pip install -r requirements.txt
```

### 2.5 验证安装

```python
python test_import.py
```

**预期输出：**

```
=======================================================
  VideoCheck Pro v3.1.2
  所有模块导入成功！
  分析器模块: 14 + 风险引擎
  PDF报告生成器: OK
  工具集: OK
=======================================================
```

---

## 3. 启动系统

```bash
python main.py
```

启动后将显示深色主题的主窗口。

---

## 4. 使用流程

### 4.1 基本使用

1. **选择视频**：点击「选择视频」按钮或直接拖拽文件到上传区
2. **查看信息**：主界面显示视频的基本参数
3. **开始检测**：点击「开始检测」按钮
4. **等待分析**：进度条显示当前进度，日志面板实时显示分析信息
5. **查看报告**：分析完成后自动打开 PDF 报告

### 4.2 支持格式

| 格式 | 扩展名 |
|------|--------|
| MPEG-4 | .mp4, .m4v |
| QuickTime | .mov |
| Audio Video Interleave | .avi |
| Matroska | .mkv |
| Flash Video | .flv |
| Windows Media | .wmv |
| MPEG | .mpeg, .mpg |

### 4.3 输出文件

运行分析后，项目目录下生成以下文件：

```
reports/鉴定报告_<文件名>.pdf    — 完整鉴定报告
json/analysis_<文件名>.json      — 结构化数据
frames/kf_*.png                  — 关键帧截图
heatmap/ela_analysis.png         — ELA热力图
heatmap/qp_distribution.png      — QP分布图
heatmap/optical_flow.png         — 光流图
heatmap/tamper_detection.png     — 篡改标记图
logs/videocheck.log              — 运行日志
```

---

## 5. 报告解读

PDF 报告包含以下章节：

1. **封面** — 文件信息、报告编号、综合评分
2. **目录** — 章节索引
3. **视频基础信息** — 分辨率、编码、码率等
4. **文件哈希校验** — MD5/SHA1/SHA256/CRC32
5. **元数据分析** — 视频来源追溯
6. **编码参数分析** — 重编码/双重压缩检测
7. **时间轴分析** — 删帧/插帧检测
8. **关键帧分析** — GOP结构分析
9. **ELA误差分析** — 错误级别分析
10. **压缩分析** — QP分布/频域分析
11. **噪声分析** — 传感器噪声一致性
12. **光流分析** — 运动连续性检测
13. **局部篡改分析** — Copy-Move检测
14. **AI生成检测** — DeepFake特征分析
15. **人脸一致性分析** — 面部合成检测
16. **音频取证分析** — 音频剪辑检测
17. **综合风险评分** — 各模块评分汇总
18. **鉴定结论** — 最终鉴定意见
19. **附录** — 评分标准、免责声明

---

## 6. 常见问题

### Q: 为什么分析速度很慢？
分析速度取决于视频长度和分辨率。系统采用采样策略（默认每 100-500 帧分析一次）来平衡速度与准确性。

### Q: 如何获得最佳分析效果？
使用原始素材分析（非转码文件），避免已编辑的视频文件。

### Q: 报告中的字体为何显示为方块？
确保系统已安装中文字体（SimSun/SimHei）。首次运行时会自动检测可用字体。

### Q: 分析结果可信吗？
系统提供的是技术分析参考，每个结论都可追溯到具体检测参数和原始数据PDF 报告中包含完整的证据链。
