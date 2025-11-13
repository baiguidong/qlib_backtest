"""
测试RSI策略修复
"""
import requests
import json

# RSI策略代码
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

def test_rsi():
    """测试RSI策略"""
    url = "http://localhost:5000/api/backtest"

    data = {
        "strategy_code": custom_strategy_code,
        "strategy_params": {"rsi_period": 14, "oversold": 30, "overbought": 70},
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "instruments": "沪深300",
        "initial_capital": 100000
    }

    print("测试 RSI 策略...")
    print(f"参数: {data['strategy_params']}")
    print(f"日期范围: {data['start_date']} 至 {data['end_date']}")
    print(f"股票: {data['instruments']}")
    print(f"初始资金: {data['initial_capital']}")
    print("-" * 50)

    try:
        response = requests.post(url, json=data, timeout=60)

        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("✓ 回测成功!")
                summary = result['results']['summary']
                print(f"\n策略: {summary['strategy']}")
                print(f"初始资金: ¥{summary['initial_capital']:,.2f}")
                print(f"最终价值: ¥{summary['final_value']:,.2f}")
                print(f"总收益率: {summary['return_pct']:.2f}%")
                print(f"夏普比率: {summary['sharpe_ratio']:.4f}")
                print(f"最大回撤: {summary['max_drawdown_pct']:.2f}%")
                print(f"交易次数: {summary['total_trades']}")
            else:
                print(f"✗ 回测失败: {result.get('error')}")
                if 'traceback' in result:
                    print("\n错误详情:")
                    print(result['traceback'])
        else:
            print(f"✗ 回测失败: {response.status_code} {response.reason} for url: {url}")
            try:
                error_data = response.json()
                if 'error' in error_data:
                    print(f"错误信息: {error_data['error']}")
                if 'traceback' in error_data:
                    print("\n错误详情:")
                    print(error_data['traceback'])
            except:
                print(f"响应内容: {response.text[:500]}")

    except requests.exceptions.Timeout:
        print("✗ 请求超时")
    except requests.exceptions.ConnectionError:
        print("✗ 无法连接到服务器")
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_rsi()
