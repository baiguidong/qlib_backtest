"""
双均线策略 (Dual Moving Average Strategy)

策略逻辑:
- 当短期均线(默认5日)上穿长期均线(默认10日)时，产生买入信号
- 当短期均线下穿长期均线时，产生卖出信号
- 其他情况持有
"""
import pandas as pd
import numpy as np
from typing import Dict, Any
from .base_strategy import BaseStrategy


class DualMAStrategy(BaseStrategy):
    """
    双均线策略

    参数说明:
        short_window (int): 短期均线窗口，默认5
        long_window (int): 长期均线窗口，默认10
        price_col (str): 用于计算均线的价格列，默认'close'
    """

    def __init__(self, short_window: int = 5, long_window: int = 10, price_col: str = 'close', **kwargs):
        """
        初始化双均线策略

        Args:
            short_window: 短期均线窗口期
            long_window: 长期均线窗口期
            price_col: 用于计算均线的价格列名
            **kwargs: 其他参数
        """
        super().__init__(**kwargs)
        self.short_window = short_window
        self.long_window = long_window
        self.price_col = price_col

        # 参数验证
        if self.short_window >= self.long_window:
            raise ValueError(f"短期窗口({short_window})必须小于长期窗口({long_window})")

        if self.short_window < 2:
            raise ValueError(f"短期窗口({short_window})必须大于等于2")

    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成交易信号

        Args:
            data: 包含股票价格数据的DataFrame

        Returns:
            pd.Series: 交易信号序列 (1: 买入, -1: 卖出, 0: 持有)
        """
        try:
            # 验证数据
            if not self.validate_data(data):
                raise ValueError("输入数据验证失败")

            # 确保数据按时间排序
            if 'datetime' in data.columns:
                data = data.sort_values('datetime')

            # 计算短期和长期均线
            short_ma = data[self.price_col].rolling(window=self.short_window, min_periods=self.short_window).mean()
            long_ma = data[self.price_col].rolling(window=self.long_window, min_periods=self.long_window).mean()

            # 初始化信号序列
            signals = pd.Series(0, index=data.index)

            # 计算均线交叉信号
            # 当短期均线 > 长期均线时为看涨，< 时为看跌
            position = (short_ma > long_ma).astype(int)

            # 计算信号变化：1表示从看跌转看涨(买入)，-1表示从看涨转看跌(卖出)
            position_change = position.diff()

            # 买入信号: 短期均线上穿长期均线 (position_change == 1)
            signals[position_change == 1] = 1

            # 卖出信号: 短期均线下穿长期均线 (position_change == -1)
            signals[position_change == -1] = -1

            # 存储均线数据用于分析
            self._last_short_ma = short_ma
            self._last_long_ma = long_ma

            return signals

        except Exception as e:
            print(f"策略执行错误: {str(e)}")
            # 返回全0信号(持有)
            return pd.Series(0, index=data.index if data is not None else [])

    def get_indicator_values(self) -> Dict[str, pd.Series]:
        """
        获取策略计算的技术指标值

        Returns:
            Dict[str, pd.Series]: 包含均线数据的字典
        """
        return {
            f'MA_{self.short_window}': getattr(self, '_last_short_ma', None),
            f'MA_{self.long_window}': getattr(self, '_last_long_ma', None)
        }

    def __str__(self) -> str:
        """返回策略的字符串表示"""
        return f"DualMAStrategy(short={self.short_window}, long={self.long_window})"


# 使用示例
if __name__ == "__main__":
    # 创建模拟数据
    dates = pd.date_range('2024-01-01', periods=100, freq='D')
    np.random.seed(42)

    # 生成模拟价格数据（随机游走）
    price = 100
    prices = []
    for _ in range(100):
        price += np.random.randn() * 2
        prices.append(price)

    data = pd.DataFrame({
        'datetime': dates,
        'close': prices,
        'open': prices,
        'high': [p * 1.02 for p in prices],
        'low': [p * 0.98 for p in prices],
        'volume': np.random.randint(1000000, 5000000, 100)
    })

    # 创建策略实例
    strategy = DualMAStrategy(short_window=5, long_window=10)

    # 生成信号
    signals = strategy.generate_signals(data)

    # 打印结果
    print(f"策略: {strategy}")
    print(f"\n信号统计:")
    print(f"买入信号: {(signals == 1).sum()}")
    print(f"卖出信号: {(signals == -1).sum()}")
    print(f"持有信号: {(signals == 0).sum()}")

    # 打印部分信号
    print(f"\n前20个信号:")
    print(signals.head(20))
