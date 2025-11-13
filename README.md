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

✅ **自定义策略代码**: 支持通过HTTP API提交自定义策略代码进行回测
✅ **HTTP API**: 提供 RESTful API 接口
✅ **参数化回测**: 支持自定义日期范围、股票代码、初始资金等参数
✅ **多股票回测**: 支持同时回测多只股票或市场指数（如CSI300、CSI500等）
✅ **市场成分股自动获取**: 支持通过qlib自动获取CSI300、CSI500等市场的成分股
✅ **可视化输出**: 自动生成收益曲线图表，支持中文显示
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

### 2. 获取可用策略信息

**接口**: `GET /api/strategies`

**响应示例**:
```json
{
  "success": true,
  "message": "请使用自定义策略代码。参考文档了解如何编写策略。",
  "strategy_base_class": "BaseStrategy",
  "required_method": "generate_signals(data: pd.DataFrame) -> pd.Series"
}
```

### 3. 执行回测

**接口**: `POST /api/backtest`

**请求参数**:

| 参数名 | 类型 | 必需 | 说明 | 示例 |
|--------|------|------|------|------|
| strategy_code | string | 是 | 策略代码字符串 | "class MyStrategy(BaseStrategy):..." |
| strategy_params | object | 否 | 策略参数 | {"short_window": 5, "long_window": 10} |
| start_date | string | 是 | 开始日期 | "2023-01-01" |
| end_date | string | 是 | 结束日期 | "2023-12-31" |
| instruments | string/array | 是 | 股票代码或市场代码 | "CSI300" / "CSI500" / ["SH600000"] |
| initial_capital | number | 否 | 初始资金（默认100000） | 100000 |

**支持的市场代码**:
- `CSI300` / `沪深300` / `HS300` - 沪深300成分股
- `CSI500` / `中证500` - 中证500成分股
- `CSI100` / `中证100` - 中证100成分股

**请求示例**:
```json
{
  "strategy_code": "class DualMAStrategy(BaseStrategy):\n    def __init__(self, short_window=5, long_window=10, **kwargs):\n        super().__init__(**kwargs)\n        self.short_window = short_window\n        self.long_window = long_window\n\n    def generate_signals(self, data):\n        short_ma = data['close'].rolling(window=self.short_window).mean()\n        long_ma = data['close'].rolling(window=self.long_window).mean()\n        signals = pd.Series(0, index=data.index)\n        signals[(short_ma > long_ma) & (short_ma.shift(1) <= long_ma.shift(1))] = 1\n        signals[(short_ma < long_ma) & (short_ma.shift(1) >= long_ma.shift(1))] = -1\n        return signals",
  "strategy_params": {
    "short_window": 5,
    "long_window": 10
  },
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "instruments": "CSI300",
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

# 定义策略代码
strategy_code = """
class DualMAStrategy(BaseStrategy):
    def __init__(self, short_window=5, long_window=10, **kwargs):
        super().__init__(**kwargs)
        self.short_window = short_window
        self.long_window = long_window

    def generate_signals(self, data):
        short_ma = data['close'].rolling(window=self.short_window).mean()
        long_ma = data['close'].rolling(window=self.long_window).mean()
        signals = pd.Series(0, index=data.index)
        signals[(short_ma > long_ma) & (short_ma.shift(1) <= long_ma.shift(1))] = 1
        signals[(short_ma < long_ma) & (short_ma.shift(1) >= long_ma.shift(1))] = -1
        return signals
"""

# 执行回测
response = requests.post(f"{API_URL}/api/backtest", json={
    "strategy_code": strategy_code,
    "strategy_params": {
        "short_window": 5,
        "long_window": 10
    },
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "instruments": "CSI300",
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

### 完整的测试客户端

参考 `test_client.py` 文件，它提供了完整的客户端实现和多个策略示例。

运行测试客户端：
```bash
python test_client.py
```

### cURL 示例

注意：cURL命令中需要将策略代码转义为JSON字符串。建议使用Python客户端或测试脚本。

```bash
curl -X POST http://localhost:5000/api/backtest \
  -H "Content-Type: application/json" \
  -d @- <<'EOF'
{
  "strategy_code": "class DualMAStrategy(BaseStrategy):\n    def generate_signals(self, data):\n        ...",
  "strategy_params": {"short_window": 5, "long_window": 10},
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "instruments": "CSI300",
  "initial_capital": 100000
}
EOF
```

## 策略开发

### 创建自定义策略

参考 `STRATEGY_SPEC.md` 文档了解策略开发规范。

基本步骤：

1. 继承 `BaseStrategy` 类
2. 实现 `generate_signals()` 方法
3. 通过 API 提交策略代码字符串

**示例：双均线策略**

```python
class DualMAStrategy(BaseStrategy):
    \"\"\"双均线策略：短期均线上穿长期均线时买入，下穿时卖出\"\"\"

    def __init__(self, short_window=5, long_window=10, **kwargs):
        super().__init__(**kwargs)
        self.short_window = short_window
        self.long_window = long_window

    def generate_signals(self, data):
        # 计算短期和长期均线
        short_ma = data['close'].rolling(window=self.short_window).mean()
        long_ma = data['close'].rolling(window=self.long_window).mean()

        # 初始化信号序列
        signals = pd.Series(0, index=data.index)

        # 金叉买入
        signals[(short_ma > long_ma) & (short_ma.shift(1) <= long_ma.shift(1))] = 1

        # 死叉卖出
        signals[(short_ma < long_ma) & (short_ma.shift(1) >= long_ma.shift(1))] = -1

        return signals

    def __str__(self):
        return f"DualMAStrategy(short={self.short_window}, long={self.long_window})"
```

**示例：RSI策略**

```python
class RSIStrategy(BaseStrategy):
    \"\"\"RSI策略：基于相对强弱指标的交易策略\"\"\"

    def __init__(self, rsi_period=14, oversold=30, overbought=70, **kwargs):
        super().__init__(**kwargs)
        self.rsi_period = rsi_period
        self.oversold = oversold
        self.overbought = overbought

    def calculate_rsi(self, prices):
        deltas = prices.diff()
        gains = deltas.where(deltas > 0, 0)
        losses = -deltas.where(deltas < 0, 0)
        avg_gains = gains.rolling(window=self.rsi_period).mean()
        avg_losses = losses.rolling(window=self.rsi_period).mean()
        rs = avg_gains / avg_losses
        return 100 - (100 / (1 + rs))

    def generate_signals(self, data):
        rsi = self.calculate_rsi(data['close'])
        signals = pd.Series(0, index=data.index)
        signals[rsi < self.oversold] = 1   # 超卖买入
        signals[rsi > self.overbought] = -1  # 超买卖出
        return signals
```

更多策略示例请参考 `test_client.py` 文件。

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
- 市场指数：
  - `"CSI300"` / `"沪深300"` / `"HS300"` - 沪深300（自动获取成分股）
  - `"CSI500"` / `"中证500"` - 中证500（自动获取成分股）
  - `"CSI100"` / `"中证100"` - 中证100（自动获取成分股）

### Q3: 如何编写自定义策略？

A: 策略必须：
1. 继承 `BaseStrategy` 类
2. 实现 `generate_signals(data)` 方法
3. 返回包含买入(1)、卖出(-1)、持有(0)信号的 pd.Series

参考 `STRATEGY_SPEC.md` 和 `test_client.py` 中的示例。

### Q4: 策略代码如何传递给API？

A: 将策略代码作为字符串通过 `strategy_code` 参数传递。注意：
- 在JSON中需要转义换行符为 `\n`
- 在Python中可以使用三引号字符串
- 参考 `test_client.py` 中的示例

### Q5: 回测结果的图表如何使用？

A: 图表以 base64 编码返回，可以：
- 直接在 HTML 中显示：`<img src="data:image/png;base64,{chart}" />`
- 解码保存为文件：`base64.b64decode(chart)`

### Q6: 图表中的中文显示为乱码怎么办？

A: 系统会自动检测并配置中文字体。如果仍有问题，请确保系统已安装中文字体：
```bash
# Ubuntu/Debian
sudo apt-get install fonts-wqy-zenhei fonts-noto-cjk

# CentOS/RHEL
sudo yum install wqy-zenhei-fonts
```

## 技术栈

- **Qlib**: 微软开源的量化投资平台
- **Flask**: 轻量级 Web 框架
- **Pandas**: 数据处理
- **NumPy**: 数值计算
- **Matplotlib**: 数据可视化

## 开发计划

- [x] 支持动态加载自定义策略代码
- [x] 支持多市场指数成分股自动获取（CSI300、CSI500等）
- [x] 改进matplotlib中文字体支持
- [ ] 支持更多市场指数（创业板指、科创50等）
- [ ] 添加数据库支持，保存历史回测记录
- [ ] 实现 WebSocket 推送回测进度
- [ ] 添加更多性能指标和分析图表
- [ ] 支持实时模拟交易
- [ ] 策略性能对比和优化建议

## 许可证

MIT License

## 联系方式

如有问题或建议，欢迎提交 Issue。
