"""
Qlib 回测 HTTP 服务

提供策略回测的 REST API 接口
"""
# 首先设置警告过滤器，避免字体相关警告
import warnings
warnings.filterwarnings('ignore', category=UserWarning, message='.*Glyph.*missing from font.*')
warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib.font_manager')

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import pandas as pd
import numpy as np
import qlib
from qlib.data import D
from qlib.constant import REG_CN
import io
import base64
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt

# 配置中文字体支持
def setup_chinese_fonts():
    """自动检测并配置中文字体"""
    import subprocess
    import matplotlib.font_manager as fm

    # 首先尝试查找系统中可用的中文字体
    chinese_fonts = []

    # 常见的中文字体列表
    font_candidates = [
        'WenQuanYi Zen Hei',     # 文泉驿正黑 (Linux常见)
        'WenQuanYi Micro Hei',   # 文泉驿微米黑
        'Noto Sans CJK SC',      # 思源黑体
        'Noto Sans CJK TC',
        'Noto Sans CJK JP',
        'Noto Sans Mono CJK SC',
        'Droid Sans Fallback',   # Android字体
        'SimHei',                # 黑体 (Windows)
        'Microsoft YaHei',       # 微软雅黑 (Windows)
        'PingFang SC',           # 苹方 (macOS)
        'Heiti SC',              # 黑体 (macOS)
        'Arial Unicode MS',      # Mac系统
        'DejaVu Sans'            # 回退字体
    ]

    # 获取系统中所有可用字体
    available_fonts = set(f.name for f in fm.fontManager.ttflist)

    # 检查哪些中文字体可用
    for font in font_candidates:
        if font in available_fonts:
            chinese_fonts.append(font)

    # 如果没有找到任何中文字体，尝试使用fc-list查找
    if not chinese_fonts:
        try:
            result = subprocess.run(
                ['fc-list', ':lang=zh', 'family'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                fonts_output = result.stdout.strip().split('\n')
                for line in fonts_output:
                    # 提取字体名称（去除样式信息）
                    font_name = line.split(',')[0].strip()
                    if font_name and font_name not in chinese_fonts:
                        chinese_fonts.append(font_name)
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            pass

    # 设置字体列表
    if chinese_fonts:
        plt.rcParams['font.sans-serif'] = chinese_fonts[:5]  # 使用前5个可用字体
        print(f"检测到中文字体: {', '.join(chinese_fonts[:3])}")
    else:
        # 如果还是没有找到，使用默认配置
        plt.rcParams['font.sans-serif'] = ['DejaVu Sans']
        print("警告: 未检测到中文字体，可能无法正确显示中文")

    # 配置其他参数
    plt.rcParams['axes.unicode_minus'] = False  # 正常显示负号
    plt.rcParams['font.size'] = 10

    # 清除字体缓存
    fm.fontManager.ttflist

# 执行字体配置
setup_chinese_fonts()
import importlib
import sys
import os
from pathlib import Path
from datetime import datetime
import traceback
import json
from abc import abstractmethod

# 添加当前目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from strategies import BaseStrategy
import ast
import textwrap

app = Flask(__name__)
CORS(app)  # 启用跨域支持

# 初始化 Qlib（使用中国A股数据）
# 注意：首次使用需要下载数据
try:
    # 尝试初始化 qlib，使用本地数据
    qlib.init(provider_uri="~/.qlib/qlib_data/cn_data", region=REG_CN)
    QLIB_INITIALIZED = True
except Exception as e:
    print(f"Qlib 初始化失败: {str(e)}")
    print("将使用模拟数据模式")
    QLIB_INITIALIZED = False


def validate_strategy_code(code):
    """
    验证策略代码的安全性

    Args:
        code: 策略代码字符串

    Returns:
        tuple: (is_valid, error_message)
    """
    # 禁止的关键字和模块
    forbidden_keywords = [
        'import os', 'import sys', 'import subprocess',
        '__import__', 'eval', 'exec', 'compile',
        'open(', 'file(', 'input(', 'raw_input(',
        '__builtins__', 'globals(', 'locals(',
        'delattr', 'setattr', 'getattr',
    ]

    # 检查禁止的关键字
    for keyword in forbidden_keywords:
        if keyword in code:
            return False, f"代码包含禁止使用的关键字或函数: {keyword}"

    # 尝试解析代码语法
    try:
        ast.parse(code)
    except SyntaxError as e:
        return False, f"代码语法错误: {str(e)}"

    # 检查是否定义了策略类
    try:
        tree = ast.parse(code)
        class_found = False
        strategy_class_name = None

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                class_found = True
                strategy_class_name = node.name
                # 检查是否继承自BaseStrategy
                for base in node.bases:
                    if isinstance(base, ast.Name) and base.id == 'BaseStrategy':
                        return True, strategy_class_name

        if class_found:
            return False, "策略类必须继承自 BaseStrategy"
        else:
            return False, "代码中未找到策略类定义"

    except Exception as e:
        return False, f"代码验证失败: {str(e)}"


def load_strategy_from_code(code, strategy_params=None):
    """
    从代码字符串动态加载策略

    Args:
        code: 策略代码字符串
        strategy_params: 策略参数字典

    Returns:
        策略实例
    """
    if strategy_params is None:
        strategy_params = {}

    # 验证代码
    is_valid, result = validate_strategy_code(code)
    if not is_valid:
        raise ValueError(f"策略代码验证失败: {result}")

    strategy_class_name = result

    # 创建一个受限的命名空间
    # 注意：需要包含足够的内置函数以支持类定义，同时保持安全性
    import builtins
    safe_builtins = {
        # 数学和逻辑运算
        'abs': abs,
        'max': max,
        'min': min,
        'sum': sum,
        'round': round,
        'pow': pow,
        # 容器和迭代
        'len': len,
        'range': range,
        'enumerate': enumerate,
        'zip': zip,
        'sorted': sorted,
        'reversed': reversed,
        'all': all,
        'any': any,
        # 类型转换
        'str': str,
        'int': int,
        'float': float,
        'bool': bool,
        'list': list,
        'dict': dict,
        'tuple': tuple,
        'set': set,
        # 对象和类相关 (必需)
        '__build_class__': builtins.__build_class__,
        'super': super,
        'isinstance': isinstance,
        'issubclass': issubclass,
        'hasattr': hasattr,
        'getattr': getattr,
        'setattr': setattr,
        'property': property,
        'staticmethod': staticmethod,
        'classmethod': classmethod,
        'type': type,
        'object': object,
        # 其他常用函数
        'print': print,
        'None': None,
        'True': True,
        'False': False,
    }

    namespace = {
        'BaseStrategy': BaseStrategy,
        'pd': pd,
        'np': np,
        'abstractmethod': abstractmethod,
        '__builtins__': safe_builtins,
        '__name__': '__main__',  # 添加 __name__ 以支持某些代码模式
    }

    # 执行代码
    try:
        exec(code, namespace)
    except Exception as e:
        raise ValueError(f"策略代码执行失败: {str(e)}")

    # 获取策略类
    if strategy_class_name not in namespace:
        raise ValueError(f"未找到策略类: {strategy_class_name}")

    strategy_class = namespace[strategy_class_name]

    # 将 pd 和 np 注入到策略类中，使其在方法中可用
    strategy_class._pd = pd
    strategy_class._np = np

    # 实例化策略
    try:
        strategy = strategy_class(**strategy_params)
        # 同时注入到实例中
        strategy.pd = pd
        strategy.np = np
    except Exception as e:
        raise ValueError(f"策略实例化失败: {str(e)}")

    return strategy


class BacktestEngine:
    """回测引擎"""

    def __init__(self, strategy, start_date, end_date, instruments, initial_capital=100000):
        """
        初始化回测引擎

        Args:
            strategy: 策略实例
            start_date: 回测开始日期 (YYYY-MM-DD)
            end_date: 回测结束日期 (YYYY-MM-DD)
            instruments: 股票代码列表或字符串
            initial_capital: 初始资金
        """
        self.strategy = strategy
        self.start_date = start_date
        self.end_date = end_date
        self.instruments = instruments if isinstance(instruments, list) else [instruments]
        self.initial_capital = initial_capital
        self.results = {}

    def get_data(self):
        """获取股票数据"""
        if QLIB_INITIALIZED:
            try:
                # 从 qlib 获取真实数据
                fields = ['$open', '$high', '$low', '$close', '$volume']
                print(self.instruments,fields,self.start_date,self.end_date)
                # 使用位置参数而不是命名参数来避免参数冲突
                df = D.features(
                    self.instruments,
                    fields,
                    self.start_date,
                    self.end_date,
                    freq='day'
                )

                # 重命名列
                df = df.reset_index()
                df.columns = ['instrument', 'datetime', 'open', 'high', 'low', 'close', 'volume']

                return df
            except TypeError as e:
                print(f"Qlib API 调用错误: {str(e)}")
                print("这可能是由于 qlib 版本不兼容或配置问题")
                print("使用模拟数据继续运行")
                return self._generate_mock_data()
            except Exception as e:
                print(f"获取真实数据失败: {str(e)}, 使用模拟数据")
                traceback.print_exc()
                return self._generate_mock_data()
        else:
            return self._generate_mock_data()

    def _generate_mock_data(self):
        """生成模拟数据用于测试"""
        print("使用模拟数据生成器")

        dates = pd.date_range(start=self.start_date, end=self.end_date, freq='D')

        all_data = []
        for idx, instrument in enumerate(self.instruments):
            # 为每个股票生成随机价格数据
            # 确保 instrument 是字符串类型以便进行 hash
            instrument_str = str(instrument)
            try:
                seed = hash(instrument_str) % (2**32)
            except Exception:
                # 如果 hash 失败，使用索引作为种子
                seed = idx

            np.random.seed(seed)
            price = 100 + np.random.randn() * 10
            prices = []

            for _ in range(len(dates)):
                # 随机游走模拟股价
                price += np.random.randn() * 2
                price = max(price, 1)  # 确保价格为正
                prices.append(price)

            df = pd.DataFrame({
                'instrument': instrument_str,
                'datetime': dates,
                'open': prices,
                'close': [p * (1 + np.random.randn() * 0.01) for p in prices],
                'high': [p * (1 + abs(np.random.randn() * 0.02)) for p in prices],
                'low': [p * (1 - abs(np.random.randn() * 0.02)) for p in prices],
                'volume': np.random.randint(1000000, 10000000, len(dates))
            })

            all_data.append(df)

        return pd.concat(all_data, ignore_index=True)

    def run(self):
        """执行回测"""
        # 获取数据
        data = self.get_data()

        if data is None or data.empty:
            raise ValueError("无法获取数据")

        # 为每个股票生成信号和执行回测
        all_results = []

        for instrument in self.instruments:
            instrument_data = data[data['instrument'] == instrument].copy()
            instrument_data = instrument_data.sort_values('datetime').reset_index(drop=True)

            # 生成交易信号
            signals = self.strategy.generate_signals(instrument_data)
            instrument_data['signal'] = signals

            # 模拟交易
            result = self._simulate_trading(instrument_data, instrument)
            all_results.append(result)

        # 汇总结果
        self.results = self._aggregate_results(all_results, data)

        return self.results

    def _simulate_trading(self, data, instrument):
        """
        模拟交易过程

        Args:
            data: 包含价格和信号的DataFrame
            instrument: 股票代码

        Returns:
            dict: 交易结果
        """
        capital = self.initial_capital / len(self.instruments)  # 均分资金
        position = 0  # 持仓数量
        cash = capital
        portfolio_values = []
        trades = []

        for idx, row in data.iterrows():
            signal = row['signal']
            price = row['close']
            date = row['datetime']

            portfolio_value = cash + position * price

            # 执行交易
            if signal == 1 and position == 0:  # 买入信号且当前无持仓
                position = cash / price  # 全仓买入
                trades.append({
                    'date': str(date),
                    'action': 'BUY',
                    'price': price,
                    'quantity': position,
                    'value': cash
                })
                cash = 0

            elif signal == -1 and position > 0:  # 卖出信号且当前有持仓
                cash = position * price  # 全部卖出
                trades.append({
                    'date': str(date),
                    'action': 'SELL',
                    'price': price,
                    'quantity': position,
                    'value': cash
                })
                position = 0

            portfolio_values.append({
                'date': date,
                'value': portfolio_value,
                'cash': cash,
                'position': position,
                'price': price
            })

        # 计算收益率
        final_value = portfolio_values[-1]['value']
        total_return = (final_value - capital) / capital

        # 计算日收益率
        values = [pv['value'] for pv in portfolio_values]
        daily_returns = pd.Series(values).pct_change().dropna()

        # 计算夏普比率 (假设无风险利率为3%)
        risk_free_rate = 0.03 / 252  # 日化无风险利率
        excess_returns = daily_returns - risk_free_rate
        sharpe_ratio = excess_returns.mean() / excess_returns.std() * np.sqrt(252) if len(excess_returns) > 0 and excess_returns.std() > 0 else 0

        # 计算最大回撤
        cumulative = (1 + daily_returns).cumprod()
        running_max = cumulative.cummax()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()

        return {
            'instrument': instrument,
            'initial_capital': capital,
            'final_value': final_value,
            'total_return': total_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'num_trades': len(trades),
            'trades': trades,
            'portfolio_values': portfolio_values
        }

    def _aggregate_results(self, all_results, data):
        """汇总多个股票的回测结果"""
        # 计算总体收益
        total_initial = sum(r['initial_capital'] for r in all_results)
        total_final = sum(r['final_value'] for r in all_results)
        total_return = (total_final - total_initial) / total_initial

        # 加权平均夏普比率和最大回撤
        weights = [r['initial_capital'] / total_initial for r in all_results]
        avg_sharpe = sum(r['sharpe_ratio'] * w for r, w in zip(all_results, weights))
        avg_max_drawdown = sum(r['max_drawdown'] * w for r, w in zip(all_results, weights))

        # 合并所有投资组合价值以计算总体曲线
        # 将日期转换为字符串以确保可哈希性
        def normalize_date(date_obj):
            """将日期对象转换为可哈希的格式"""
            if isinstance(date_obj, (pd.Timestamp, datetime)):
                return date_obj
            elif isinstance(date_obj, str):
                return pd.Timestamp(date_obj)
            elif isinstance(date_obj, dict):
                # 如果日期是字典格式，尝试提取有用的信息
                return pd.Timestamp(str(date_obj))
            else:
                return pd.Timestamp(str(date_obj))

        all_dates = sorted(set(normalize_date(pv['date']) for r in all_results for pv in r['portfolio_values']))
        total_portfolio_values = []

        for date in all_dates:
            total_value = 0
            for result in all_results:
                # 找到该日期的价值
                date_values = [pv for pv in result['portfolio_values'] if normalize_date(pv['date']) == date]
                if date_values:
                    total_value += date_values[0]['value']

            total_portfolio_values.append({
                'date': date,
                'value': total_value
            })

        return {
            'summary': {
                'initial_capital': self.initial_capital,
                'final_value': total_final,
                'total_return': total_return,
                'return_pct': total_return * 100,
                'sharpe_ratio': avg_sharpe,
                'max_drawdown': avg_max_drawdown,
                'max_drawdown_pct': avg_max_drawdown * 100,
                'num_instruments': len(self.instruments),
                'total_trades': sum(r['num_trades'] for r in all_results),
                'start_date': self.start_date,
                'end_date': self.end_date,
                'strategy': str(self.strategy)
            },
            'by_instrument': all_results,
            'portfolio_values': total_portfolio_values
        }

    def generate_chart(self):
        """生成收益曲线图"""
        if not self.results:
            raise ValueError("请先运行回测")

        portfolio_values = self.results['portfolio_values']
        dates = [pv['date'] for pv in portfolio_values]
        values = [pv['value'] for pv in portfolio_values]

        # 计算基准线（初始资金）
        baseline = [self.initial_capital] * len(dates)

        # 创建图表
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(dates, values, label='策略收益', linewidth=2, color='#2E86AB')
        ax.plot(dates, baseline, label='初始资金', linestyle='--', alpha=0.7, color='#A23B72')

        # 设置标题和标签，使用fontproperties确保中文显示
        ax.set_title('回测收益曲线', fontsize=14, fontweight='bold', pad=20)
        ax.set_xlabel('日期', fontsize=12)
        ax.set_ylabel('资产价值 (元)', fontsize=12)

        # 设置图例
        ax.legend(loc='best', framealpha=0.9)

        # 网格和样式
        ax.grid(True, alpha=0.3, linestyle='--')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()

        # 保存到内存
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
        buf.seek(0)
        plt.close(fig)

        # 转换为 base64
        img_base64 = base64.b64encode(buf.read()).decode('utf-8')

        return img_base64


@app.route('/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    return jsonify({
        'status': 'ok',
        'qlib_initialized': QLIB_INITIALIZED,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/backtest', methods=['POST'])
def backtest():
    """
    回测接口

    请求参数 (JSON):
        strategy_code: 策略代码（Python代码字符串）或策略名称
        strategy_params: 策略参数字典（可选）
        start_date: 开始日期 (YYYY-MM-DD)
        end_date: 结束日期 (YYYY-MM-DD)
        instruments: 股票代码列表或单个代码
        initial_capital: 初始资金（可选，默认100000）

    响应 (JSON):
        success: 是否成功
        results: 回测结果
        chart: 收益曲线图（base64编码）
    """
    try:
        data = request.get_json()

        # 验证参数
        required_params = ['start_date', 'end_date', 'instruments']
        for param in required_params:
            if param not in data:
                return jsonify({
                    'success': False,
                    'error': f'缺少必需参数: {param}'
                }), 400

        # 获取参数
        start_date = data['start_date']
        end_date = data['end_date']
        instruments = data['instruments']
        initial_capital = data.get('initial_capital', 100000)
        strategy_params = data.get('strategy_params', {})

        # 处理股票代码
        if isinstance(instruments, str):
            # 如果是市场代码（如 "CSI300", "CSI500" 等），使用qlib获取成分股
            market_map = {
                'CSI300': 'csi300',
                '沪深300': 'csi300',
                'HS300': 'csi300',
                'CSI500': 'csi500',
                '中证500': 'csi500',
                'CSI100': 'csi100',
                '中证100': 'csi100',
            }

            market_key = instruments.upper()
            if market_key in market_map or instruments in market_map:
                qlib_market = market_map.get(market_key) or market_map.get(instruments)

                if QLIB_INITIALIZED:
                    try:
                        # 使用qlib获取市场成分股
                        instruments = D.instruments(market=qlib_market)
                        if instruments is None or len(instruments) == 0:
                            raise ValueError(f"未能获取{qlib_market}的成分股")
                        print(f"从qlib获取到 {len(instruments)} 只 {qlib_market} 成分股")
                    except Exception as e:
                        print(f"获取市场成分股失败: {str(e)}，使用示例股票代码")
                        # 回退到示例股票代码
                        instruments = ['SH600000', 'SH600016', 'SH600019', 'SH600028', 'SH600030']
                else:
                    # qlib未初始化，使用示例股票代码
                    print(f"Qlib未初始化，使用示例股票代码代替 {qlib_market}")
                    instruments = ['SH600000', 'SH600016', 'SH600019', 'SH600028', 'SH600030']
            else:
                instruments = [instruments]

        # 创建策略实例
        strategy_code = data.get('strategy_code')

        # 验证必须提供策略代码
        if not strategy_code:
            return jsonify({
                'success': False,
                'error': '必须提供 strategy_code 参数（策略代码字符串）'
            }), 400

        # 加载自定义策略代码
        try:
            strategy = load_strategy_from_code(strategy_code, strategy_params)
        except Exception as e:
            return jsonify({
                'success': False,
                'error': f'策略代码加载失败: {str(e)}'
            }), 400

        # 创建回测引擎并运行
        engine = BacktestEngine(
            strategy=strategy,
            start_date=start_date,
            end_date=end_date,
            instruments=instruments,
            initial_capital=initial_capital
        )

        results = engine.run()
        chart = engine.generate_chart()

        # 转换日期对象为字符串
        def convert_dates(obj):
            if isinstance(obj, dict):
                return {k: convert_dates(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_dates(item) for item in obj]
            elif isinstance(obj, (pd.Timestamp, datetime)):
                return obj.strftime('%Y-%m-%d')
            else:
                return obj

        results = convert_dates(results)

        return jsonify({
            'success': True,
            'results': results,
            'chart': chart
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/strategies', methods=['GET'])
def list_strategies():
    """列出可用的策略"""
    return jsonify({
        'success': True,
        'message': '请使用自定义策略代码。参考文档了解如何编写策略。',
        'strategy_base_class': 'BaseStrategy',
        'required_method': 'generate_signals(data: pd.DataFrame) -> pd.Series'
    })


@app.route('/', methods=['GET'])
def index():
    """首页"""
    return """
    <html>
    <head>
        <title>Qlib 回测服务</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
            h1 { color: #333; }
            .endpoint { background: #f5f5f5; padding: 15px; margin: 10px 0; border-radius: 5px; }
            code { background: #e0e0e0; padding: 2px 5px; border-radius: 3px; }
        </style>
    </head>
    <body>
        <h1>Qlib 回测服务 API</h1>
        <p>欢迎使用 Qlib 回测服务！</p>

        <h2>可用接口：</h2>

        <div class="endpoint">
            <h3>GET /health</h3>
            <p>健康检查</p>
        </div>

        <div class="endpoint">
            <h3>GET /api/strategies</h3>
            <p>获取可用策略列表</p>
        </div>

        <div class="endpoint">
            <h3>POST /api/backtest</h3>
            <p>执行回测</p>
            <p>参数示例:</p>
            <pre><code>{
    "strategy_code": "class MyStrategy(BaseStrategy):\\n    def generate_signals(self, data):\\n        ...",
    "strategy_params": {},
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "instruments": "CSI300",
    "initial_capital": 100000
}</code></pre>
        </div>

        <p>Qlib 状态: <strong>""" + ('已初始化' if QLIB_INITIALIZED else '模拟数据模式') + """</strong></p>
    </body>
    </html>
    """


if __name__ == '__main__':
    # 启动服务
    port = int(os.environ.get('PORT', 5000))
    print(f"启动 Qlib 回测服务于端口 {port}")
    print(f"Qlib 初始化状态: {'成功' if QLIB_INITIALIZED else '失败（使用模拟数据）'}")
    app.run(host='0.0.0.0', port=port, debug=True)
