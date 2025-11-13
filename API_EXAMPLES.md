# API 使用示例配置文件

这个文件包含了各种 API 调用示例，可以直接用于测试。

## 示例 1: 基础回测 - 沪深300，默认参数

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

## 示例 2: 短期交易策略 - 快速均线

```json
{
  "strategy_code": "DualMAStrategy",
  "strategy_params": {
    "short_window": 3,
    "long_window": 7
  },
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "instruments": "沪深300",
  "initial_capital": 100000
}
```

## 示例 3: 长期投资策略 - 慢速均线

```json
{
  "strategy_code": "DualMAStrategy",
  "strategy_params": {
    "short_window": 20,
    "long_window": 50
  },
  "start_date": "2022-01-01",
  "end_date": "2023-12-31",
  "instruments": "沪深300",
  "initial_capital": 500000
}
```

## 示例 4: 单只股票回测

```json
{
  "strategy_code": "DualMAStrategy",
  "strategy_params": {
    "short_window": 5,
    "long_window": 10
  },
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "instruments": "SH600000",
  "initial_capital": 100000
}
```

## 示例 5: 多只股票组合

```json
{
  "strategy_code": "DualMAStrategy",
  "strategy_params": {
    "short_window": 5,
    "long_window": 10
  },
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "instruments": ["SH600000", "SH600016", "SH600019"],
  "initial_capital": 300000
}
```

## 示例 6: 最近一个月回测

```json
{
  "strategy_code": "DualMAStrategy",
  "strategy_params": {
    "short_window": 3,
    "long_window": 10
  },
  "start_date": "2023-11-01",
  "end_date": "2023-12-01",
  "instruments": "沪深300",
  "initial_capital": 100000
}
```

## cURL 命令示例

### 健康检查
```bash
curl http://localhost:5000/health
```

### 获取策略列表
```bash
curl http://localhost:5000/api/strategies
```

### 执行回测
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

## Python 代码示例

### 快速测试
```python
import requests

response = requests.post('http://localhost:5000/api/backtest', json={
    "strategy_code": "DualMAStrategy",
    "strategy_params": {"short_window": 5, "long_window": 10},
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "instruments": "沪深300",
    "initial_capital": 100000
})

result = response.json()
print(f"收益率: {result['results']['summary']['return_pct']:.2f}%")
```

### 参数优化示例
```python
import requests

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
        "strategy_code": "DualMAStrategy",
        "strategy_params": {"short_window": short, "long_window": long},
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "instruments": "沪深300",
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

## JavaScript 示例 (fetch API)

```javascript
// 执行回测
fetch('http://localhost:5000/api/backtest', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    strategy_code: 'DualMAStrategy',
    strategy_params: {
      short_window: 5,
      long_window: 10
    },
    start_date: '2023-01-01',
    end_date: '2023-12-31',
    instruments: '沪深300',
    initial_capital: 100000
  })
})
.then(response => response.json())
.then(data => {
  if (data.success) {
    console.log('收益率:', data.results.summary.return_pct.toFixed(2) + '%');
    // 显示图表
    document.getElementById('chart').src = 'data:image/png;base64,' + data.chart;
  }
})
.catch(error => console.error('Error:', error));
```
