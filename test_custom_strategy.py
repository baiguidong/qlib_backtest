"""
测试自定义策略功能

演示如何使用自定义策略代码进行回测
"""
import requests
import json

# 自定义策略代码示例：简单的MACD策略
custom_strategy_code = """
class MACDStrategy(BaseStrategy):
    \"\"\"MACD策略：基于移动平均线收敛/发散指标\"\"\"

    def __init__(self, fast_period=12, slow_period=26, signal_period=9, **kwargs):
        super().__init__(**kwargs)
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.signal_period = signal_period

    def calculate_macd(self, prices):
        \"\"\"计算MACD指标\"\"\"
        # 计算快速和慢速EMA
        ema_fast = prices.ewm(span=self.fast_period, adjust=False).mean()
        ema_slow = prices.ewm(span=self.slow_period, adjust=False).mean()

        # MACD线 = 快速EMA - 慢速EMA
        macd_line = ema_fast - ema_slow

        # 信号线 = MACD线的EMA
        signal_line = macd_line.ewm(span=self.signal_period, adjust=False).mean()

        return macd_line, signal_line

    def generate_signals(self, data):
        \"\"\"
        生成交易信号

        逻辑:
        1. 计算MACD线和信号线
        2. MACD线上穿信号线 = 买入信号
        3. MACD线下穿信号线 = 卖出信号
        \"\"\"
        # 计算MACD
        macd_line, signal_line = self.calculate_macd(data['close'])

        # 初始化信号序列
        signals = pd.Series(0, index=data.index)

        # 计算MACD和信号线的差值
        macd_diff = macd_line - signal_line
        macd_diff_change = macd_diff.diff()

        # MACD上穿信号线：买入
        signals[macd_diff_change > 0] = 1

        # MACD下穿信号线：卖出
        signals[macd_diff_change < 0] = -1

        return signals

    def __str__(self):
        return f"MACDStrategy(fast={self.fast_period}, slow={self.slow_period}, signal={self.signal_period})"
"""


def test_custom_strategy():
    """测试自定义策略"""
    url = "http://localhost:5000/api/backtest"

    # 请求参数
    data = {
        "strategy_code": custom_strategy_code,
        "strategy_params": {
            "fast_period": 12,
            "slow_period": 26,
            "signal_period": 9
        },
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "instruments": "沪深300",
        "initial_capital": 100000
    }

    print("正在测试自定义MACD策略...")
    print("-" * 60)

    try:
        response = requests.post(url, json=data, timeout=60)
        response.raise_for_status()

        result = response.json()

        if result.get('success'):
            print("✓ 自定义策略测试成功!")
            print("\n回测结果:")
            summary = result['results']['summary']
            print(f"  策略: {summary['strategy']}")
            print(f"  初始资金: ¥{summary['initial_capital']:,.2f}")
            print(f"  最终价值: ¥{summary['final_value']:,.2f}")
            print(f"  总收益率: {summary['return_pct']:.2f}%")
            print(f"  夏普比率: {summary['sharpe_ratio']:.4f}")
            print(f"  最大回撤: {summary['max_drawdown_pct']:.2f}%")
            print(f"  交易次数: {summary['total_trades']}")
        else:
            print(f"✗ 测试失败: {result.get('error')}")
            if 'traceback' in result:
                print("\n错误详情:")
                print(result['traceback'])

    except requests.exceptions.ConnectionError:
        print("✗ 无法连接到服务器")
        print("请先启动回测服务: python backtest_service.py")
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")


def test_invalid_strategy():
    """测试无效策略代码（用于验证安全检查）"""
    url = "http://localhost:5000/api/backtest"

    # 包含危险代码的策略
    invalid_code = """
class BadStrategy(BaseStrategy):
    def generate_signals(self, data):
        import os
        os.system('ls')  # 这应该被阻止
        return pd.Series(0, index=data.index)
"""

    data = {
        "strategy_code": invalid_code,
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "instruments": "SH600000"
    }

    print("\n\n正在测试安全检查...")
    print("-" * 60)

    try:
        response = requests.post(url, json=data, timeout=10)
        result = response.json()

        if not result.get('success'):
            print("✓ 安全检查生效! 危险代码被阻止:")
            print(f"  错误信息: {result.get('error')}")
        else:
            print("✗ 警告: 危险代码未被阻止!")

    except requests.exceptions.ConnectionError:
        print("✗ 无法连接到服务器")
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")


if __name__ == "__main__":
    print("=" * 60)
    print("自定义策略功能测试")
    print("=" * 60)

    # 测试1: 正常的自定义策略
    test_custom_strategy()

    # 测试2: 安全检查
    test_invalid_strategy()

    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)
