# Qlib 策略代码规范

## 1. 策略基类要求

所有策略必须继承自 `BaseStrategy` 类，并实现以下核心方法：

### 1.1 必需方法

```python
class BaseStrategy:
    def __init__(self, **kwargs):
        """初始化策略参数"""
        pass

    def generate_signals(self, data):
        """
        生成交易信号

        参数:
            data: pd.DataFrame - 包含股票数据的DataFrame

        返回:
            pd.Series - 交易信号序列 (1: 买入, -1: 卖出, 0: 持有)
        """
        pass
```

## 2. 策略命名规范

- 策略文件名使用小写字母和下划线：`dual_ma_strategy.py`
- 策略类名使用驼峰命名法：`DualMAStrategy`
- 策略类名应以 `Strategy` 结尾

## 3. 代码结构规范

```python
"""
策略文件头部注释模板
"""
import pandas as pd
import numpy as np
from typing import Dict, Any


class StrategyName(BaseStrategy):
    """
    策略描述

    参数说明:
        param1: 参数1描述
        param2: 参数2描述
    """

    def __init__(self, **kwargs):
        """初始化策略参数"""
        super().__init__()
        self.param1 = kwargs.get('param1', default_value)
        self.param2 = kwargs.get('param2', default_value)

    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """生成交易信号"""
        # 实现信号生成逻辑
        pass
```

## 4. 数据格式规范

### 4.1 输入数据格式

策略接收的 `data` DataFrame 应包含以下列：
- `datetime`: 时间索引
- `instrument`: 股票代码
- `open`: 开盘价
- `high`: 最高价
- `low`: 最低价
- `close`: 收盘价
- `volume`: 成交量

### 4.2 输出信号格式

- `1` 或 `True`: 买入信号
- `-1` 或 `False`: 卖出信号
- `0` 或 `None`: 持有/无操作

## 5. 技术指标计算规范

### 5.1 使用标准库

推荐使用以下库计算技术指标：
- pandas 的滚动函数：`rolling()`, `ewm()`
- numpy 的统计函数
- qlib 内置的 operators

### 5.2 指标命名规范

- 均线：`ma_5`, `ma_10`, `ema_20`
- MACD：`macd`, `macd_signal`, `macd_hist`
- RSI：`rsi_14`
- 布林带：`bb_upper`, `bb_middle`, `bb_lower`

## 6. 错误处理规范

策略代码应包含适当的错误处理：

```python
def generate_signals(self, data: pd.DataFrame) -> pd.Series:
    try:
        # 数据验证
        if data is None or data.empty:
            raise ValueError("输入数据为空")

        # 策略逻辑
        signals = self._calculate_signals(data)

        return signals

    except Exception as e:
        print(f"策略执行错误: {str(e)}")
        return pd.Series(0, index=data.index)
```

## 7. 性能优化规范

- 使用向量化操作替代循环
- 避免在循环中进行 DataFrame 操作
- 合理使用缓存机制
- 对大数据集使用分块处理

## 8. 文档规范

每个策略文件应包含：
- 文件头部的策略说明文档
- 类的文档字符串 (docstring)
- 方法的文档字符串
- 参数说明和返回值说明
- 使用示例

## 9. 测试规范

每个策略应提供：
- 单元测试文件
- 回测示例代码
- 参数说明文档
