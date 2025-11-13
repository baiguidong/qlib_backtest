"""
Qlib 策略基类

定义了所有策略必须实现的接口
"""
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BaseStrategy(ABC):
    """
    策略基类

    所有自定义策略必须继承此类并实现 generate_signals 方法
    """

    def __init__(self, **kwargs):
        """
        初始化策略参数

        Args:
            **kwargs: 策略参数字典
        """
        self.name = self.__class__.__name__
        self.params = kwargs

    @abstractmethod
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成交易信号

        Args:
            data: 包含股票数据的DataFrame，必须包含以下列：
                - datetime: 时间索引
                - instrument: 股票代码
                - open: 开盘价
                - high: 最高价
                - low: 最低价
                - close: 收盘价
                - volume: 成交量

        Returns:
            pd.Series: 交易信号序列
                1 或 True: 买入信���
                -1 或 False: 卖出信号
                0 或 None: 持有/无操作
        """
        pass

    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        验证输入数据格式

        Args:
            data: 输入的DataFrame

        Returns:
            bool: 数据格式是否正确
        """
        required_columns = ['close']

        if data is None or data.empty:
            return False

        # 检查必需的列是否存在
        for col in required_columns:
            if col not in data.columns:
                print(f"警告: 缺少必需的列 '{col}'")
                return False

        return True

    def get_params(self) -> Dict[str, Any]:
        """
        获取策略参数

        Returns:
            Dict[str, Any]: 策略参数字典
        """
        return self.params

    def __str__(self) -> str:
        """返回策略的字符串表示"""
        return f"{self.name}(params={self.params})"
