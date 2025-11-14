#!/usr/bin/env python3
"""
测试回测服务修复
"""
import sys
import traceback

# 测试简单的策略代码
strategy_code = """
class SimpleMAStrategy(BaseStrategy):
    '''简单移动平均策略'''

    def __init__(self, short_window=5, long_window=20):
        super().__init__(short_window=short_window, long_window=long_window)
        self.short_window = short_window
        self.long_window = long_window

    def generate_signals(self, data):
        '''生成交易信号'''
        # 使用注入的 pd 和 np
        signals = self.pd.Series(0, index=data.index)

        if len(data) < self.long_window:
            return signals

        # 计算移动平均
        short_ma = data['close'].rolling(window=self.short_window).mean()
        long_ma = data['close'].rolling(window=self.long_window).mean()

        # 生成信号
        signals[short_ma > long_ma] = 1  # 买入
        signals[short_ma < long_ma] = -1  # 卖出

        return signals
"""

def test_backtest():
    """测试回测功能"""
    print("=" * 60)
    print("测试回测服务修复")
    print("=" * 60)

    try:
        # 导入必要的模块
        from backtest_service import load_strategy_from_code, BacktestEngine

        print("\n1. 测试策略代码加载...")
        strategy = load_strategy_from_code(strategy_code, {"short_window": 5, "long_window": 20})
        print(f"   ✓ 策略加载成功: {strategy}")

        print("\n2. 测试回测引擎初始化...")
        engine = BacktestEngine(
            strategy=strategy,
            start_date="2023-01-01",
            end_date="2023-01-31",
            instruments=["SH600000", "SH600016"],
            initial_capital=100000
        )
        print("   ✓ 回测引擎初始化成功")

        print("\n3. 测试数据获取...")
        data = engine.get_data()
        print(f"   ✓ 数据获取成功: {len(data)} 行数据")
        print(f"   - 列名: {list(data.columns)}")
        print(f"   - 股票代码: {data['instrument'].unique()}")
        print(f"   - 日期范围: {data['datetime'].min()} 到 {data['datetime'].max()}")

        print("\n4. 测试回测执行...")
        results = engine.run()
        print("   ✓ 回测执行成功")

        print("\n5. 回测结果摘要:")
        summary = results['summary']
        print(f"   - 初始资金: {summary['initial_capital']:.2f}")
        print(f"   - 最终价值: {summary['final_value']:.2f}")
        print(f"   - 总收益率: {summary['return_pct']:.2f}%")
        print(f"   - 夏普比率: {summary['sharpe_ratio']:.4f}")
        print(f"   - 最大回撤: {summary['max_drawdown_pct']:.2f}%")
        print(f"   - 交易次数: {summary['total_trades']}")

        print("\n6. 测试图表生成...")
        chart = engine.generate_chart()
        print(f"   ✓ 图表生成成功 (base64 长度: {len(chart)} 字符)")

        print("\n" + "=" * 60)
        print("所有测试通过! ✓")
        print("=" * 60)

        return True

    except Exception as e:
        print(f"\n✗ 测试失败: {str(e)}")
        print("\n详细错误信息:")
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_backtest()
    sys.exit(0 if success else 1)
