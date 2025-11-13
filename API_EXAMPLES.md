# API 使用示例

这个文件包含了各种 API 调用示例，可以直接用于测试。

## 重要说明

**策略代码格式**: 从当前版本开始，`strategy_code` 参数必须是完整的策略代码字符串，而不是策略名称。策略代码必须：
1. 继承 `BaseStrategy` 类
2. 实现 `generate_signals(data)` 方法
3. 在JSON中使用 `\n` 转义换行符

**推荐方式**: 使用 `test_client.py` 中的 Python 客户端进行测试，它会自动处理策略代码字符串。

## 策略代码示例

### 双均线策略代码

```python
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
```

### RSI策略代码

```python
class RSIStrategy(BaseStrategy):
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
        signals[rsi < self.oversold] = 1
        signals[rsi > self.overbought] = -1
        return signals
```

## Python 代码示例（推荐）

### 示例 1: 基础回测 - CSI300，双均线策略

```python
import requests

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

response = requests.post('http://localhost:5000/api/backtest', json={
    "strategy_code": strategy_code,
    "strategy_params": {"short_window": 5, "long_window": 10},
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "instruments": "CSI300",
    "initial_capital": 100000
})

result = response.json()
if result['success']:
    summary = result['results']['summary']
    print(f"收益率: {summary['return_pct']:.2f}%")
    print(f"夏普比率: {summary['sharpe_ratio']:.2f}")
    print(f"最大回撤: {summary['max_drawdown_pct']:.2f}%")
```

### 示例 2: 单只股票回测

```python
import requests

strategy_code = """..."""  # 使用完整的策略代码

response = requests.post('http://localhost:5000/api/backtest', json={
    "strategy_code": strategy_code,
    "strategy_params": {"short_window": 5, "long_window": 10},
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "instruments": "SH600000",
    "initial_capital": 100000
})

result = response.json()
print(f"收益率: {result['results']['summary']['return_pct']:.2f}%")
```

### 示例 3: 多市场指数对比

```python
import requests

strategy_code = """..."""  # 使用完整的策略代码

# 测试不同市场
markets = ["CSI300", "CSI500", "CSI100"]

for market in markets:
    response = requests.post('http://localhost:5000/api/backtest', json={
        "strategy_code": strategy_code,
        "strategy_params": {"short_window": 5, "long_window": 10},
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "instruments": market,
        "initial_capital": 100000
    })

    result = response.json()
    if result['success']:
        ret = result['results']['summary']['return_pct']
        print(f"{market}: {ret:.2f}%")
```

### 示例 4: 参数优化

```python
import requests

strategy_code = """..."""  # 使用完整的策略代码

# 测试不同的均线参数组合
params_list = [
    (3, 7),
    (5, 10),
    (10, 20),
    (20, 50)
]

best_return = -float('inf')
best_params = None

for short, long in params_list:
    response = requests.post('http://localhost:5000/api/backtest', json={
        "strategy_code": strategy_code,
        "strategy_params": {"short_window": short, "long_window": long},
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "instruments": "CSI300",
        "initial_capital": 100000
    })

    result = response.json()
    if result['success']:
        ret = result['results']['summary']['total_return']
        print(f"参数 ({short}, {long}): 收益率 {ret*100:.2f}%")

        if ret > best_return:
            best_return = ret
            best_params = (short, long)

print(f"\n最佳参数: {best_params}, 收益率: {best_return*100:.2f}%")
```

### 示例 5: 保存回测结果和图表

```python
import requests
from base64 import b64decode
import json

strategy_code = """..."""  # 使用完整的策略代码

response = requests.post('http://localhost:5000/api/backtest', json={
    "strategy_code": strategy_code,
    "strategy_params": {"short_window": 5, "long_window": 10},
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "instruments": "CSI300",
    "initial_capital": 100000
})

result = response.json()

if result['success']:
    # 保存结果到JSON文件
    with open('backtest_result.json', 'w', encoding='utf-8') as f:
        json.dump(result['results'], f, ensure_ascii=False, indent=2)

    # 保存图表
    with open('backtest_chart.png', 'wb') as f:
        f.write(b64decode(result['chart']))

    print("结果已保存到 backtest_result.json")
    print("图表已保存到 backtest_chart.png")
```

## cURL 示例

### 健康检查
```bash
curl http://localhost:5000/health
```

### 获取策略信息
```bash
curl http://localhost:5000/api/strategies
```

### 执行回测

注意：在 cURL 中使用策略代码比较复杂，建议使用 Python 客户端。如果必须使用 cURL，需要将策略代码转换为单行JSON字符串：

```bash
curl -X POST http://localhost:5000/api/backtest \
  -H "Content-Type: application/json" \
  -d @request.json
```

其中 `request.json` 包含完整的请求体（包括转义后的策略代码）。

## 使用测试客户端（最简单的方式）

系统提供了完整的测试客户端 `test_client.py`，包含多个策略示例：

```bash
# 运行所有示例
python test_client.py

# 查看测试客户端的代码学习如何使用
cat test_client.py
```

测试客户端包含：
- 双均线策略示例
- RSI策略示例
- 完整的错误处理
- 图表保存功能

## 支持的市场代码

- `CSI300` / `沪深300` / `HS300` - 沪深300成分股
- `CSI500` / `中证500` - 中证500成分股
- `CSI100` / `中证100` - 中证100成分股
- 单只股票：`SH600000`, `SZ000001` 等
- 多只股票：`["SH600000", "SH600016"]`

## 更多信息

- 完整文档请参考 [README.md](README.md)
- 策略开发规范请参考 [STRATEGY_SPEC.md](STRATEGY_SPEC.md)
- 快速入门请参考 [QUICKSTART.md](QUICKSTART.md)
