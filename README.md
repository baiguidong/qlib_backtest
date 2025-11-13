# Qlib 量化回测系统

基于 Qlib 框架的量化策略回测系统，提供 HTTP API 接口，支持自定义策略、参数化回测和可视化结果输出。

## 目录结构

```
/data/backtest/
├── strategies/                 # 策略目录
│   ├── __init__.py
│   ├── base_strategy.py       # 策略基类
│   └── dual_ma_strategy.py    # 双均线策略实现
├── backtest_service.py        # HTTP 服务主文件
├── requirements.txt           # Python 依赖
├── STRATEGY_SPEC.md          # 策略代码规范文档
└── README.md                 # 本文件
```

## 功能特性

✅ **双均线策略**: 内置经典双均线交易策略
✅ **HTTP API**: 提供 RESTful API 接口
✅ **参数化回测**: 支持自定义日期范围、股票代码、初始资金等参数
✅ **多股票回测**: 支持同时回测多只股票或股票池（如沪深300）
✅ **可视化输出**: 自动生成收益曲线图表
✅ **详细指标**: 计算收益率、夏普比率、最大回撤等关键指标
✅ **模拟数据模式**: 在无法获取真实数据时自动使用模拟数据

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 初始化 Qlib 数据（可选）

如果需要使用真实的中国A股数据：

```bash
# 下载并初始化 qlib 数据
python -c "import qlib; from qlib.data import D; qlib.init(provider_uri='~/.qlib/qlib_data/cn_data', region='cn'); D.calendar(start_time='2020-01-01', end_time='2024-01-01')"
```

注意：如果不初始化，系统会自动使用模拟数据模式。

### 3. 启动服务

```bash
python backtest_service.py
```

服务默认运行在 `http://localhost:5000`

## API 接口文档

### 1. 健康检查

**接口**: `GET /health`

**响应示例**:
```json
{
  "status": "ok",
  "qlib_initialized": true,
  "timestamp": "2024-01-15T10:30:00"
}
```

### 2. 获取可用策略列表

**接口**: `GET /api/strategies`

**响应示例**:
```json
{
  "success": true,
  "strategies": [
    {
      "name": "DualMAStrategy",
      "description": "双均线策略：当短期均线上穿长期均线时买入，下穿时卖出",
      "parameters": {
        "short_window": {
          "type": "int",
          "default": 5,
          "description": "短期均线窗口"
        },
        "long_window": {
          "type": "int",
          "default": 10,
          "description": "长期均线窗口"
        }
      }
    }
  ]
}
```

### 3. 执行回测

**接口**: `POST /api/backtest`

**请求参数**:

| 参数名 | 类型 | 必需 | 说明 | 示例 |
|--------|------|------|------|------|
| strategy_code | string | 否 | 策略名称 | "DualMAStrategy" |
| strategy_params | object | 否 | 策略参数 | {"short_window": 5, "long_window": 10} |
| start_date | string | 是 | 开始日期 | "2023-01-01" |
| end_date | string | 是 | 结束日期 | "2023-12-31" |
| instruments | string/array | 是 | 股票代码 | "沪深300" 或 ["SH600000"] |
| initial_capital | number | 否 | 初始资金（默认100000） | 100000 |

**请求示例**:
```json
{
  "strategy_code": "DualMAStrategy",
  "strategy_params": {
    "short_window": 5,
    "long_window": 10
  },
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "instruments": "沪深300",
  "initial_capital": 100000
}
```

**响应示例**:
```json
{
  "success": true,
  "results": {
    "summary": {
      "initial_capital": 100000,
      "final_value": 115230.45,
      "total_return": 0.1523,
      "return_pct": 15.23,
      "sharpe_ratio": 1.45,
      "max_drawdown": -0.0823,
      "max_drawdown_pct": -8.23,
      "num_instruments": 5,
      "total_trades": 48,
      "start_date": "2023-01-01",
      "end_date": "2023-12-31",
      "strategy": "DualMAStrategy(short=5, long=10)"
    },
    "by_instrument": [
      {
        "instrument": "SH600000",
        "initial_capital": 20000,
        "final_value": 23046.09,
        "total_return": 0.1523,
        "sharpe_ratio": 1.34,
        "max_drawdown": -0.0765,
        "num_trades": 10,
        "trades": [...]
      }
    ],
    "portfolio_values": [...]
  },
  "chart": "base64_encoded_image_string"
}
```

## 使用示例

### Python 客户端示例

```python
import requests
import json
from base64 import b64decode

# API 地址
API_URL = "http://localhost:5000"

# 执行回测
response = requests.post(f"{API_URL}/api/backtest", json={
    "strategy_code": "DualMAStrategy",
    "strategy_params": {
        "short_window": 5,
        "long_window": 10
    },
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "instruments": "沪深300",
    "initial_capital": 100000
})

# 解析结果
result = response.json()

if result['success']:
    summary = result['results']['summary']
    print(f"初始资金: {summary['initial_capital']}")
    print(f"最终价值: {summary['final_value']:.2f}")
    print(f"总收益率: {summary['return_pct']:.2f}%")
    print(f"夏普比率: {summary['sharpe_ratio']:.2f}")
    print(f"最大回撤: {summary['max_drawdown_pct']:.2f}%")

    # 保存图表
    with open('backtest_chart.png', 'wb') as f:
        f.write(b64decode(result['chart']))
    print("图表已保存到 backtest_chart.png")
else:
    print(f"回测失败: {result['error']}")
```

### cURL 示例

```bash
curl -X POST http://localhost:5000/api/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "strategy_code": "DualMAStrategy",
    "strategy_params": {"short_window": 5, "long_window": 10},
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "instruments": "沪深300",
    "initial_capital": 100000
  }'
```

## 策略开发

### 创建自定义策略

参考 `STRATEGY_SPEC.md` 文档了解策略开发规范。

基本步骤：

1. 在 `strategies/` 目录下创建新的策略文件
2. 继承 `BaseStrategy` 类
3. 实现 `generate_signals()` 方法
4. 在 `strategies/__init__.py` 中导出策略类

**示例**:

```python
from .base_strategy import BaseStrategy
import pandas as pd

class MyStrategy(BaseStrategy):
    def __init__(self, param1=10, **kwargs):
        super().__init__(**kwargs)
        self.param1 = param1

    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        # 实现你的策略逻辑
        signals = pd.Series(0, index=data.index)
        # ... 计算信号 ...
        return signals
```

## 双均线策略说明

### 策略逻辑

1. **计算均线**: 计算短期（默认5日）和长期（默认10日）移动平均线
2. **买入信号**: 当短期均线从下方穿过长期均线（金叉）时，产生买入信号
3. **卖出信号**: 当短期均线从上方穿过长期均线（死叉）时，产生卖出信号
4. **持有**: 其他情况下保持当前仓位

### 策略参数

- `short_window`: 短期均线窗口期，默认值为 5
- `long_window`: 长期均线窗口期，默认值为 10
- `price_col`: 用于计算均线的价格列，默认为 'close'（收盘价）

### 适用场景

双均线策略适用于：
- 趋势明显的市场环境
- 中长期投资
- 流动性好的大盘股

### 局限性

- 在震荡市中可能产生频繁的错误信号
- 存在滞后性，可能错过最佳买卖点
- 参数需要根据不同市场和股票进行优化

## 回测指标说明

### 总收益率 (Total Return)
投资组合从初始资金到最终价值的收益百分比。

**计算公式**: `(最终价值 - 初始资金) / 初始资金 × 100%`

### 夏普比率 (Sharpe Ratio)
衡量风险调整后收益的指标，数值越高表示单位风险下的收益越好。

**计算公式**: `(年化收益率 - 无风险利率) / 年化波动率`

**评价标准**:
- < 1: 表现一般
- 1-2: 表现良好
- 2-3: 表现优秀
- \> 3: 表现卓越

### 最大回撤 (Maximum Drawdown)
投资组合从峰值到谷底的最大跌幅，反映策略的风险控制能力。

**计算公式**: `(谷底价值 - 峰值价值) / 峰值价值 × 100%`

## 常见问题

### Q1: Qlib 初始化失败怎么办？

A: 系统会自动切换到模拟数据模式。如需使用真实数据，请按照"初始化 Qlib 数据"步骤操作。

### Q2: 支持哪些股票代码格式？

A:
- 单只股票：`"SH600000"` (上海)、`"SZ000001"` (深圳)
- 多只股票：`["SH600000", "SH600016"]`
- 股票池：`"沪深300"` 或 `"CSI300"`

### Q3: 如何调整策略参数？

A: 在 `strategy_params` 中传入参数，例如：
```json
{
  "strategy_params": {
    "short_window": 3,
    "long_window": 20
  }
}
```

### Q4: 回测结果的图表如何使用？

A: 图表以 base64 编码返回，可以：
- 直接在 HTML 中显示：`<img src="data:image/png;base64,{chart}" />`
- 解码保存为文件：`base64.b64decode(chart)`

## 技术栈

- **Qlib**: 微软开源的量化投资平台
- **Flask**: 轻量级 Web 框架
- **Pandas**: 数据处理
- **NumPy**: 数值计算
- **Matplotlib**: 数据可视化

## 开发计划

- [ ] 支持更多内置策略（MACD、RSI、布林带等）
- [ ] 支持动态加载自定义策略代码
- [ ] 添加数据库支持，保存历史回测记录
- [ ] 实现 WebSocket 推送回测进度
- [ ] 添加更多性能指标和分析图表
- [ ] 支持实时模拟交易

## 许可证

MIT License

## 联系方式

如有问题或建议，欢迎提交 Issue。
