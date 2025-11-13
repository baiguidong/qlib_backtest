"""
Qlib 回测服务测试客户端

演示如何使用 API 进行回测
"""
import requests
import json
from base64 import b64decode
from datetime import datetime, timedelta


class BacktestClient:
    """回测服务客户端"""

    def __init__(self, base_url="http://localhost:5000"):
        """
        初始化客户端

        Args:
            base_url: API 服务地址
        """
        self.base_url = base_url

    def health_check(self):
        """健康检查"""
        try:
            response = requests.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"健康检查失败: {str(e)}")
            return None

    def list_strategies(self):
        """获取可用策略列表"""
        try:
            response = requests.get(f"{self.base_url}/api/strategies")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"获取策略列表失败: {str(e)}")
            return None

    def run_backtest(self,
                     strategy_code,
                     strategy_params=None,
                     start_date=None,
                     end_date=None,
                     instruments="CSI300",
                     initial_capital=100000):
        """
        执行回测

        Args:
            strategy_code: 策略代码字符串（必须提供）
            strategy_params: 策略参数字典
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            instruments: 股票代码或市场代码（如"CSI300", "CSI500"）
            initial_capital: 初始资金

        Returns:
            dict: 回测结果
        """
        # 默认日期：过去一年
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')

        # 默认策略参数
        if strategy_params is None:
            strategy_params = {}

        # 构建请求数据
        data = {
            "strategy_code": strategy_code,
            "strategy_params": strategy_params,
            "start_date": start_date,
            "end_date": end_date,
            "instruments": instruments,
            "initial_capital": initial_capital
        }

        try:
            print(f"正在执行回测...")
            print(f"策略: {strategy_code}")
            print(f"参数: {strategy_params}")
            print(f"日期范围: {start_date} 至 {end_date}")
            print(f"股票: {instruments}")
            print(f"初始资金: {initial_capital}")
            print("-" * 50)

            response = requests.post(
                f"{self.base_url}/api/backtest",
                json=data,
                timeout=60
            )
            response.raise_for_status()

            result = response.json()

            if result.get('success'):
                print("✓ 回测成功!")
                return result
            else:
                print(f"✗ 回测失败: {result.get('error')}")
                return None

        except requests.exceptions.Timeout:
            print("✗ 请求超时")
            return None
        except Exception as e:
            print(f"✗ 回测失败: {str(e)}")
            return None

    def print_results(self, result):
        """
        打印回测结果

        Args:
            result: 回测结果字典
        """
        if not result or not result.get('success'):
            print("无有效结果可显示")
            return

        summary = result['results']['summary']

        print("\n" + "=" * 50)
        print("回测结果摘要")
        print("=" * 50)

        print(f"\n策略信息:")
        print(f"  策略: {summary['strategy']}")
        print(f"  回测期间: {summary['start_date']} 至 {summary['end_date']}")
        print(f"  股票数量: {summary['num_instruments']}")
        print(f"  交易次数: {summary['total_trades']}")

        print(f"\n收益指标:")
        print(f"  初始资金: ¥{summary['initial_capital']:,.2f}")
        print(f"  最终价值: ¥{summary['final_value']:,.2f}")
        print(f"  总收益率: {summary['return_pct']:.2f}%")

        print(f"\n风险指标:")
        print(f"  夏普比率: {summary['sharpe_ratio']:.4f}")
        print(f"  最大回撤: {summary['max_drawdown_pct']:.2f}%")

        # 评价
        print(f"\n策略评价:")
        if summary['return_pct'] > 0:
            print(f"  ✓ 策略盈利")
        else:
            print(f"  ✗ 策略亏损")

        if summary['sharpe_ratio'] > 1:
            print(f"  ✓ 风险调整后收益良好")
        else:
            print(f"  ⚠ 风险调整后收益一般")

        if abs(summary['max_drawdown_pct']) < 10:
            print(f"  ✓ 回撤控制较好")
        else:
            print(f"  ⚠ 回撤较大，需注意风险")

        print("=" * 50)

    def save_chart(self, result, filename="backtest_chart.png"):
        """
        保存图表

        Args:
            result: 回测结果字典
            filename: 保存的文件名
        """
        if not result or not result.get('success'):
            print("无有效图表可保存")
            return

        try:
            chart_data = result.get('chart')
            if chart_data:
                with open(filename, 'wb') as f:
                    f.write(b64decode(chart_data))
                print(f"✓ 图表已保存到: {filename}")
            else:
                print("✗ 结果中不包含图表数据")
        except Exception as e:
            print(f"✗ 保存图表失败: {str(e)}")


def main():
    """主函数：演示用法"""
    # 创建客户端
    client = BacktestClient("http://localhost:5000")

    # 1. 健康检查
    print("1. 执行健康检查...")
    health = client.health_check()
    if health:
        print(f"✓ 服务状态: {health['status']}")
        print(f"✓ Qlib 状态: {'已初始化' if health['qlib_initialized'] else '模拟数据模式'}")
    else:
        print("✗ 服务不可用，请确保服务已启动")
        return

    print("\n" + "-" * 50 + "\n")

    # 2. 获取策略信息
    print("2. 获取策略信息...")
    strategies = client.list_strategies()
    if strategies and strategies.get('success'):
        print(f"✓ {strategies.get('message')}")
        print(f"  基类: {strategies.get('strategy_base_class')}")
        print(f"  必需方法: {strategies.get('required_method')}")

    print("\n" + "-" * 50 + "\n")

    # 3. 执行回测示例
    print("3. 执行回测示例...")

    # 示例1: 自定义双均线策略
    print("\n示例1: 双均线策略 (5日/10日)")
    dual_ma_strategy_code = """
class DualMAStrategy(BaseStrategy):
    \"\"\"双均线策略：短期均线上穿长期均线时买入，下穿时卖出\"\"\"

    def __init__(self, short_window=5, long_window=10, **kwargs):
        super().__init__(**kwargs)
        self.short_window = short_window
        self.long_window = long_window

    def generate_signals(self, data):
        \"\"\"生成交易信号\"\"\"
        # 计算短期和长期均线
        short_ma = data['close'].rolling(window=self.short_window).mean()
        long_ma = data['close'].rolling(window=self.long_window).mean()

        # 初始化信号序列
        signals = pd.Series(0, index=data.index)

        # 金叉买入：短期均线上穿长期均线
        signals[(short_ma > long_ma) & (short_ma.shift(1) <= long_ma.shift(1))] = 1

        # 死叉卖出：短期均线下穿长期均线
        signals[(short_ma < long_ma) & (short_ma.shift(1) >= long_ma.shift(1))] = -1

        return signals

    def __str__(self):
        return f"DualMAStrategy(short={self.short_window}, long={self.long_window})"
"""

    result = client.run_backtest(
        strategy_code=dual_ma_strategy_code,
        strategy_params={"short_window": 5, "long_window": 10},
        start_date="2023-01-01",
        end_date="2023-12-31",
        instruments="CSI300",
        initial_capital=100000
    )

    if result:
        client.print_results(result)
        client.save_chart(result, "backtest_dual_ma.png")

    print("\n" + "-" * 50 + "\n")

    # 示例2: 自定义RSI策略
    print("\n示例2: 自定义RSI策略")

    # 自定义策略代码示例
    custom_strategy_code = """
class RSIStrategy(BaseStrategy):
    \"\"\"RSI策略：基于相对强弱指标的交易策略\"\"\"

    def __init__(self, rsi_period=14, oversold=30, overbought=70, **kwargs):
        super().__init__(**kwargs)
        self.rsi_period = rsi_period
        self.oversold = oversold
        self.overbought = overbought

    def calculate_rsi(self, prices):
        \"\"\"计算RSI指标\"\"\"
        # 计算价格变化
        deltas = prices.diff()

        # 分离上涨和下跌
        gains = deltas.where(deltas > 0, 0)
        losses = -deltas.where(deltas < 0, 0)

        # 计算平均涨幅和跌幅
        avg_gains = gains.rolling(window=self.rsi_period, min_periods=self.rsi_period).mean()
        avg_losses = losses.rolling(window=self.rsi_period, min_periods=self.rsi_period).mean()

        # 计算RS和RSI
        rs = avg_gains / avg_losses
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def generate_signals(self, data):
        \"\"\"
        生成交易信号

        逻辑:
        1. 计算RSI指标
        2. RSI < oversold (超卖) = 买入信号
        3. RSI > overbought (超买) = 卖出信号
        \"\"\"
        # 计算RSI
        rsi = self.calculate_rsi(data['close'])

        # 初始化信号序列
        signals = pd.Series(0, index=data.index)

        # 超卖时买入
        signals[rsi < self.oversold] = 1

        # 超买时卖出
        signals[rsi > self.overbought] = -1

        return signals

    def __str__(self):
        return f"RSIStrategy(period={self.rsi_period}, oversold={self.oversold}, overbought={self.overbought})"
"""

    result2 = client.run_backtest(
        strategy_code=custom_strategy_code,
        strategy_params={"rsi_period": 14, "oversold": 30, "overbought": 70},
        start_date="2023-01-01",
        end_date="2023-12-31",
        instruments="CSI300",
        initial_capital=100000
    )

    if result2:
        client.print_results(result2)
        client.save_chart(result2, "backtest_rsi.png")

    print("\n完成!")


if __name__ == "__main__":
    main()
