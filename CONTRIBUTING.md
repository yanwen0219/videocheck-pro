# 贡献指南

感谢您对 VideoCheck Pro 的关注！欢迎通过以下方式参与项目：

---

## 报告问题

- 使用 GitHub Issues 提交 bug 报告
- 描述复现步骤、预期行为和实际行为
- 附上相关日志和截图

## 提交代码

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 遵循编码规范（见下文）
4. 提交更改 (`git commit -m "Add amazing feature"`)
5. 推送到分支 (`git push origin feature/amazing-feature`)
6. 创建 Pull Request

## 编码规范

- **Python 版本**: 3.12+
- **代码风格**: 遵循 PEP 8
- **类型标注**: 所有公共 API 必须包含类型标注
- **命名约定**:
  - 类名: `PascalCase`
  - 函数/方法: `snake_case`
  - 常量: `UPPER_CASE`
- **模块规范**:
  - 每个模块必须包含类级 docstring
  - 公共方法必须包含 docstring
  - 所有异常必须记录或向上传播
- **导入顺序**: 标准库 → 第三方库 → 本地模块

## 添加新分析器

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

然后在以下位置注册：
1. `analyzers/__init__.py` 中导入
2. `risk_engine.py` 中添加权重
3. `gui/main_window.py` 中添加模块列表

## 测试

提交前请确保：
- 所有文件通过语法检查
- 所有模块正确导入
- 现有功能不受影响

```bash
python -c "import py_compile; py_compile.compile('main.py', doraise=True)"
python -c "import sys; sys.path.insert(0, 'src'); from videocheck.analyzers import *"
```

## 协议

提交代码即表示您同意将您的贡献按照 [MIT 许可证](LICENSE) 授权。
