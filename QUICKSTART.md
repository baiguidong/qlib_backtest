# 快速入门指南

本指南帮助你在 5 分钟内启动并运行 Qlib 回测系统。

## 步骤 1: 安装依赖 (1分钟)

```bash
cd /data/backtest
pip install -r requirements.txt
```

**预期输出**: 安装 qlib, flask, pandas, numpy, matplotlib 等依赖包

## 步骤 2: 启动服务 (1分钟)

```bash
python backtest_service.py
```

**或使用启动脚本**:
```bash
./start.sh
```

**预期输出**:
```
启动 Qlib 回测服务于端口 5000
Qlib 初始化状态: 失败（使用模拟数据）
 * Running on http://0.0.0.0:5000
```

> 💡 提示: 如果没有 qlib 数据，系统会自动使用模拟数据模式

## 步骤 3: 测试服务 (1分钟)

**方法 1: 使用浏览器**

访问: http://localhost:5000

你会看到 API 文档页面

**方法 2: 使用测试客户端**

打开新的终端窗口:

```bash
cd /data/backtest
python test_client.py
```

**预期输出**:
```
1. 执行健康检查...
✓ 服务状态: ok
✓ Qlib 状态: 模拟数据模式

2. 获取策略信息...
✓ 请使用自定义策略代码。参考文档了解如何编写策略。
  基类: BaseStrategy
  必需方法: generate_signals(data: pd.DataFrame) -> pd.Series

3. 执行回测示例...
```

## 步骤 4: 执行你的第一个回测 (2分钟)

### 使用 Python 测试客户端（推荐）

最简单的方式是使用提供的测试客户端：

```bash
python test_client.py
```

它会自动执行多个回测示例，包括双均线策略和RSI策略。

### 使用 Python 自定义脚本

创建文件 `my_first_backtest.py`:

```python
import requests
from base64 import b64decode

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
response = requests.post('http://localhost:5000/api/backtest', json={
    "strategy_code": strategy_code,
    "strategy_params": {"short_window": 5, "long_window": 10},
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "instruments": "CSI300",
    "initial_capital": 100000
})

result = response.json()

# 打印结果
if result['success']:
    summary = result['results']['summary']
    print(f"初始资金: ¥{summary['initial_capital']:,}")
    print(f"最终价值: ¥{summary['final_value']:,.2f}")
    print(f"收益率: {summary['return_pct']:.2f}%")
    print(f"夏普比率: {summary['sharpe_ratio']:.2f}")
    print(f"最大回撤: {summary['max_drawdown_pct']:.2f}%")

    # 保存图表
    with open('my_chart.png', 'wb') as f:
        f.write(b64decode(result['chart']))
    print("\n图表已保存到 my_chart.png")
else:
    print(f"错误: {result['error']}")
```

运行:
```bash
python my_first_backtest.py
```

**预期输出**:
```
初始资金: ¥100,000
最终价值: ¥115,230.45
收益率: 15.23%
夏普比率: 1.45
最大回撤: -8.23%

图表已保存到 my_chart.png
```

## 下一步

### 学习更多

- 📖 阅读 [README.md](README.md) 了解详细功能
- 📋 查看 [API_EXAMPLES.md](API_EXAMPLES.md) 了解更多 API 用法
- 📐 阅读 [STRATEGY_SPEC.md](STRATEGY_SPEC.md) 学习如何编写自定义策略

### 尝试不同的参数

修改 `strategy_params` 来调整策略行为：
- 短期策略: `{"short_window": 3, "long_window": 7}`
- 长期策略: `{"short_window": 20, "long_window": 50}`

### 测试不同的股票和市场

修改 `instruments` 参数：
- 单只股票: `"SH600000"`
- 多只股票: `["SH600000", "SH600016", "SH600019"]`
- 沪深300: `"CSI300"` 或 `"沪深300"` 或 `"HS300"`
- 中证500: `"CSI500"` 或 `"中证500"`
- 中证100: `"CSI100"` 或 `"中证100"`

### 开发自定义策略

策略必须：
1. 继承 `BaseStrategy` 类
2. 实现 `generate_signals(data)` 方法
3. 返回包含买入(1)、卖出(-1)、持有(0)信号的 pd.Series

参考 `test_client.py` 中的多个策略示例，包括：
- 双均线策略 (DualMAStrategy)
- RSI策略 (RSIStrategy)

详细的策略开发规范请参考 `STRATEGY_SPEC.md`。

## 常见问题

### Q: 端口被占用怎么办?

```bash
# 使用其他端口
PORT=8080 python backtest_service.py
```

### Q: 如何使用真实数据?

```bash
# 下载 qlib 数据（需要较长时间）
python -c "import qlib; qlib.init(provider_uri='~/.qlib/qlib_data/cn_data', region='cn')"
```

### Q: 服务启动失败?

检查依赖是否正确安装:
```bash
pip install -r requirements.txt --upgrade
```

## 帮助

如遇到问题:
1. 检查服务日志输出
2. 确保所有依赖已安装
3. 验证 Python 版本 >= 3.8
4. 查看 README.md 中的常见问题部分

祝使用愉快! 🚀
