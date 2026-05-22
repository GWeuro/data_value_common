# data_value_common

场景组件库、插件库、公共规则与模板库。

## 定位

`data_value_common` 是共享 Python library，提供可复用、可组合、可测试的场景能力。  
它**不**单独部署成服务，而是作为依赖被 `data_value_inference` 和其他业务项目安装。

## 安装

```bash
# 开发环境（editable 安装）
pip install -e ".[dev]"

# 生产环境
pip install data-value-common==0.1.0
```

## 模块概览

| 模块 | 说明 |
|------|------|
| `core` | 日志、异常、JSON 工具、路径工具 |
| `components` | 字段解析、规则引擎、Prompt 片段、输出结构 |
| `scenarios` | 场景插件（base、enterprise、weather、grid、city_governance） |
| `plugin_api` | 插件协议与注册中心 |

## 快速使用

```python
from data_value_common.core.json_utils import extract_json_object
from data_value_common.components.fields import parse_raw_fields
from data_value_common.plugin_api.registry import ScenarioRegistry

# 解析 LLM 输出中的 JSON
result = extract_json_object('```json\n{"key": "value"}\n```')

# 解析字段输入
fields = parse_raw_fields("客户编号, 订单时间, 订单金额")

# 加载场景插件
registry = ScenarioRegistry()
registry.discover_builtin()
```

## 测试

```bash
pytest -q tests/
```
