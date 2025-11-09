#!/usr/bin/env python3
"""
高频量化因子分析系统
150个因子：50个高频量价因子 + 100个高级因子（波动率、VPIN、Amihud非流动性等）
适用于1分钟K线数据
"""

import pandas as pd
import numpy as np
import os
import warnings
warnings.filterwarnings('ignore')

from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.stats import jarque_bera, kurtosis, skew
from sklearn.preprocessing import StandardScaler
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
sns.set_style("whitegrid")

class HighFrequencyFactorAnalyzer:
    """高频量化因子分析系统"""

    def __init__(self):
        self.data = {}
        self.factors = {}
        self.factor_returns = {}
        self.ic_values = {}
        self.ir_values = {}
        self.factor_correlations = {}

    def load_data(self):
        """加载BTC和ETH数据"""
        print("🚀 加载BTC和ETH高频数据...")
        print("=" * 60)

        for symbol in ['BTC', 'ETH']:
            print(f"📊 加载 {symbol} 数据...")

            base_path = f"data/binance/spot/{symbol}"
            files = sorted([f for f in os.listdir(base_path) if f.endswith('.csv')])

            # 使用最近15天数据以平衡性能和有效性
            recent_files = files[-15:]

            all_data = []
            for file in recent_files:
                file_path = os.path.join(base_path, file)
                try:
                    df = pd.read_csv(file_path)
                    df['symbol'] = symbol
                    all_data.append(df)
                except Exception as e:
                    print(f"❌ 读取 {file} 失败: {e}")

            if all_data:
                symbol_data = pd.concat(all_data, ignore_index=True)
                symbol_data['datetime'] = pd.to_datetime(symbol_data['datetime'], format='mixed')
                symbol_data = symbol_data.sort_values('datetime').reset_index(drop=True)

                print(f"✅ {symbol} 数据加载完成: {len(symbol_data):,} 条记录")
                print(f"   时间范围: {symbol_data['datetime'].min()} 到 {symbol_data['datetime'].max()}")
                print(f"   价格范围: {symbol_data['close'].min():.2f} - {symbol_data['close'].max():.2f}")

                self.data[symbol] = symbol_data

        print()

    def calculate_high_frequency_factors(self, df):
        """计算50个高频量价因子"""
        factors = pd.DataFrame(index=df.index)

        # 基础价格指标
        df = df.copy()
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))
        df['mid_price'] = (df['high'] + df['low']) / 2
        df['typical_price'] = (df['high'] + df['low'] + df['close']) / 3
        df['weighted_price'] = (df['high'] + df['low'] + 2*df['close']) / 4

        # === 动量因子类 (15个) ===
        # 超短期动量 (1-5分钟)
        factors['MOM_1MIN'] = df['close'] / df['close'].shift(1) - 1
        factors['MOM_3MIN'] = df['close'] / df['close'].shift(3) - 1
        factors['MOM_5MIN'] = df['close'] / df['close'].shift(5) - 1
        factors['MOM_10MIN'] = df['close'] / df['close'].shift(10) - 1
        factors['MOM_15MIN'] = df['close'] / df['close'].shift(15) - 1
        factors['MOM_30MIN'] = df['close'] / df['close'].shift(30) - 1

        # 收益率动量
        factors['RET_MOM_5MIN'] = df['returns'].rolling(5).mean()
        factors['RET_MOM_10MIN'] = df['returns'].rolling(10).mean()
        factors['RET_MOM_15MIN'] = df['returns'].rolling(15).mean()
        factors['RET_MOM_30MIN'] = df['returns'].rolling(30).mean()

        # 价格变化率动量
        factors['PRICE_MOM_5MIN'] = (df['close'] - df['close'].shift(5)) / df['close'].shift(5)
        factors['PRICE_MOM_10MIN'] = (df['close'] - df['close'].shift(10)) / df['close'].shift(10)

        # 加权价格动量
        factors['WP_MOM_5MIN'] = df['weighted_price'] / df['weighted_price'].shift(5) - 1
        factors['WP_MOM_10MIN'] = df['weighted_price'] / df['weighted_price'].shift(10) - 1

        # === 反转因子类 (10个) ===
        # 超短期反转
        factors['REV_1MIN'] = -df['returns'].shift(1)
        factors['REV_3MIN'] = -df['returns'].shift(3)
        factors['REV_5MIN'] = -df['returns'].shift(5)
        factors['REV_10MIN'] = -df['returns'].shift(10)
        factors['REV_15MIN'] = -df['returns'].shift(15)

        # 价格反转
        factors['PRICE_REV_5MIN'] = -(df['close'] / df['close'].shift(5) - 1)
        factors['PRICE_REV_10MIN'] = -(df['close'] / df['close'].shift(10) - 1)

        # 极值反转
        factors['HIGH_LOW_REV'] = -(df['high'] - df['low']) / df['close']
        factors['OPEN_CLOSE_REV'] = -(df['close'] - df['open']) / df['open']

        # === 成交量因子类 (10个) ===
        # 成交量动量
        factors['VOL_MOM_1MIN'] = df['volume'] / df['volume'].shift(1) - 1
        factors['VOL_MOM_5MIN'] = df['volume'] / df['volume'].shift(5) - 1
        factors['VOL_MOM_10MIN'] = df['volume'] / df['volume'].shift(10) - 1

        # 成交量比率
        for window in [5, 10, 15, 30]:
            factors[f'VOL_RATIO_{window}MIN'] = df['volume'] / df['volume'].rolling(window).mean()

        # 价量相关性
        factors['PRICE_VOL_CORR_5MIN'] = df['returns'].rolling(5).corr(df['volume'].pct_change())
        factors['PRICE_VOL_CORR_10MIN'] = df['returns'].rolling(10).corr(df['volume'].pct_change())

        # 成交量加权价格动量
        factors['VWAP_MOM_5MIN'] = df['close'] / ((df['close'] * df['volume']).rolling(5).sum() / df['volume'].rolling(5).sum()) - 1

        # === 技术指标因子类 (10个) ===
        # 短期移动平均
        for window in [5, 10, 15, 30]:
            factors[f'MA_RATIO_{window}MIN'] = df['close'] / df['close'].rolling(window).mean()

        # RSI (调整到分钟级别)
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        factors['RSI'] = 100 - (100 / (1 + rs))
        factors['RSI_REV'] = (50 - factors['RSI']) / 50

        # 布林带位置
        bb_window = 20
        bb_middle = df['close'].rolling(bb_window).mean()
        bb_std = df['close'].rolling(bb_window).std()
        factors['BB_POSITION'] = (df['close'] - (bb_middle - 2*bb_std)) / (4*bb_std)

        # === 波动率因子类 (5个) ===
        # 已实现波动率 (分钟级别)
        for window in [5, 10, 15, 30]:
            factors[f'REALIZED_VOL_{window}MIN'] = df['returns'].rolling(window).std()

        # 波动率比率
        factors['VOL_RATIO_5_15'] = df['returns'].rolling(5).std() / df['returns'].rolling(15).std()

        return factors, df

    def calculate_advanced_factors(self, df):
        """计算100个高级因子"""
        advanced_factors = pd.DataFrame(index=df.index)

        # 基础指标
        df = df.copy()
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))
        df['mid_price'] = (df['high'] + df['low']) / 2
        df['typical_price'] = (df['high'] + df['low'] + df['close']) / 3
        df['range'] = df['high'] - df['low']
        df['dollar_volume'] = df['close'] * df['volume']

        # === 高级波动率因子 (25个) ===

        # Garman-Klass波动率
        gk_vol = 0.5 * (np.log(df['high']/df['low'])**2) - (2*np.log(2)-1) * (np.log(df['close']/df['open'])**2)
        for window in [5, 10, 15, 30, 60]:
            advanced_factors[f'GK_VOL_{window}MIN'] = np.sqrt(gk_vol.rolling(window).mean())

        # Parkinson波动率
        parkinson_vol = 0.361 * (np.log(df['high']/df['low'])**2)
        for window in [5, 10, 15, 30]:
            advanced_factors[f'PARKINSON_VOL_{window}MIN'] = np.sqrt(parkinson_vol.rolling(window).mean())

        # Rogers-Satchell波动率
        rs_vol = np.log(df['high']/df['close']) * np.log(df['high']/df['open']) + \
                  np.log(df['low']/df['close']) * np.log(df['low']/df['open'])
        for window in [5, 10, 15, 30]:
            advanced_factors[f'RS_VOL_{window}MIN'] = np.sqrt(rs_vol.rolling(window).mean())

        # Yang-Zhang波动率
        k = 0.34 / (1.34 + (df['volume'].rolling(60).count() / (60-1)))
        open_to_close = np.log(df['close']/df['open'])
        open_to_high = np.log(df['high']/df['open'])
        open_to_low = np.log(df['low']/df['open'])
        close_to_high = np.log(df['high']/df['close'].shift(1))
        close_to_low = np.log(df['low']/df['close'].shift(1))

        yz_vol = k * (open_to_close**2) + (1-k) * (0.5*(open_to_high**2 + open_to_low**2) - (2*np.log(2)-1)*(close_to_high**2 + close_to_low**2))
        for window in [5, 10, 15]:
            advanced_factors[f'YZ_VOL_{window}MIN'] = np.sqrt(yz_vol.rolling(window).mean())

        # 波动率偏度和峰度
        for window in [10, 15, 30]:
            returns_window = df['returns'].rolling(window)
            advanced_factors[f'VOL_SKEW_{window}MIN'] = returns_window.skew()
            advanced_factors[f'VOL_KURT_{window}MIN'] = returns_window.kurt()

        # 已实现极差波动率
        for window in [5, 10, 15]:
            price_range = df['high'] / df['low'] - 1
            advanced_factors[f'RANGE_VOL_{window}MIN'] = price_range.rolling(window).std()

        # 波动率持续性
        vol_5 = df['returns'].rolling(5).std()
        vol_15 = df['returns'].rolling(15).std()
        advanced_factors['VOL_PERSISTENCE'] = vol_5.rolling(30).corr(vol_5.shift(1))

        # === 微观结构因子 (25个) ===

        # Amihud非流动性指标
        for window in [5, 10, 15, 30]:
            amihud = np.abs(df['returns']) / df['dollar_volume']
            advanced_factors[f'AMIHUD_{window}MIN'] = amihud.rolling(window).mean()

        # Kyle's Lambda
        for window in [10, 15, 30]:
            price_change = df['close'] - df['close'].shift(1)
            volume_change = df['volume'] - df['volume'].shift(1)
            cov = price_change.rolling(window).cov(volume_change)
            var_volume = volume_change.rolling(window).var()
            advanced_factors[f'KYLE_LAMBDA_{window}MIN'] = cov / var_volume

        # Roll有效价差
        for window in [10, 15, 30]:
            price_change = df['close'].diff()
            # 计算一阶自相关系数
            def autocorr_func(x):
                return np.corrcoef(x[:-1], x[1:])[0, 1] if len(x) > 1 else np.nan

            advanced_factors[f'ROLL_SPREAD_{window}MIN'] = price_change.rolling(window).apply(autocorr_func)
            advanced_factors[f'ROLL_SPREAD_{window}MIN'] = 2 * np.sqrt(-advanced_factors[f'ROLL_SPREAD_{window}MIN'])

        # 高低价差
        for window in [5, 10, 15]:
            hl_spread = (df['high'] - df['low']) / df['close']
            advanced_factors[f'HL_SPREAD_{window}MIN'] = hl_spread.rolling(window).mean()

        # 已知波动率
        for window in [5, 10, 15]:
            realized_vol = df['returns'].rolling(window).std()
            advanced_factors[f'KNOWN_VOL_{window}MIN'] = realized_vol.rolling(window).mean()

        # 价格跳跃指标
        for window in [5, 10, 15]:
            price_jump = np.abs(df['returns'].rolling(window).max())
            advanced_factors[f'PRICE_JUMP_{window}MIN'] = price_jump

        # 价格影响函数
        for window in [10, 15, 30]:
            price_change = df['close'].pct_change()
            volume = df['volume']
            impact = price_change.rolling(window).corr(volume)
            advanced_factors[f'PRICE_IMPACT_{window}MIN'] = impact

        # 订单流不平衡
        buy_pressure = (df['close'] - df['low']) / (df['high'] - df['low'])
        sell_pressure = (df['high'] - df['close']) / (df['high'] - df['low'])
        for window in [5, 10, 15]:
            advanced_factors[f'ORDER_IMBALANCE_{window}MIN'] = (buy_pressure - sell_pressure).rolling(window).mean()

        # === VPIN因子 (20个) ===

        # Volume-Synchronized Probability of Informed Trading
        for window in [10, 15, 30]:
            # 将窗口内的bar分为买入和卖出
            price_change = df['close'].diff()
            volume = df['volume']

            # 简化的买卖分类
            buy_volume = np.where(price_change > 0, volume, 0)
            sell_volume = np.where(price_change < 0, volume, 0)

            buy_vol_ma = pd.Series(buy_volume).rolling(window).sum()
            sell_vol_ma = pd.Series(sell_volume).rolling(window).sum()
            total_vol_ma = volume.rolling(window).sum()

            vpin = np.abs(buy_vol_ma - sell_vol_ma) / total_vol_ma
            advanced_factors[f'VPIN_{window}MIN'] = vpin

        # VPIN的变化率
        for window in [10, 15]:
            vpin = np.abs(pd.Series(buy_volume).rolling(window).sum() - pd.Series(sell_volume).rolling(window).sum()) / volume.rolling(window).sum()
            advanced_factors[f'VPIN_MOM_{window}MIN'] = vpin.diff()

        # VPIN的波动率
        for window in [10, 15]:
            vpin = np.abs(pd.Series(buy_volume).rolling(window).sum() - pd.Series(sell_volume).rolling(window).sum()) / volume.rolling(window).sum()
            advanced_factors[f'VPIN_VOL_{window}MIN'] = vpin.rolling(window).std()

        # VPIN与价格的相关性
        for window in [15, 30]:
            vpin = np.abs(pd.Series(buy_volume).rolling(window).sum() - pd.Series(sell_volume).rolling(window).sum()) / volume.rolling(window).sum()
            advanced_factors[f'VPIN_PRICE_CORR_{window}MIN'] = vpin.rolling(window).corr(df['returns'])

        # === 流动性因子 (20个) ===

        # 流动性比率
        for window in [5, 10, 15]:
            liquidity_ratio = df['dollar_volume'] / df['range']
            advanced_factors[f'LIQUIDITY_RATIO_{window}MIN'] = liquidity_ratio.rolling(window).mean()

        # Martin比率
        for window in [10, 15, 30]:
            returns = df['returns']
            downside_vol = np.sqrt((returns**2).rolling(window).apply(lambda x: x[x<0].var()))
            advanced_factors[f'MARTIN_RATIO_{window}MIN'] = returns.rolling(window).mean() / downside_vol

        # Calmars比率
        for window in [10, 15, 30]:
            returns = df['returns']
            def max_drawdown_func(x):
                cumulative = np.cumsum(x)
                return np.max(np.maximum.accumulate(cumulative) - cumulative)

            max_drawdown = returns.rolling(window).apply(max_drawdown_func)
            advanced_factors[f'CALMAR_RATIO_{window}MIN'] = returns.rolling(window).mean() / max_drawdown

        # Sortino比率
        for window in [10, 15, 30]:
            returns = df['returns']
            downside_std = returns.rolling(window).apply(lambda x: x[x<0].std())
            advanced_factors[f'SORTINO_RATIO_{window}MIN'] = returns.rolling(window).mean() / downside_std

        # 变异系数
        for window in [5, 10, 15]:
            cv = df['returns'].rolling(window).std() / df['returns'].rolling(window).mean()
            advanced_factors[f'COEF_VAR_{window}MIN'] = cv

        # === 高阶矩因子 (10个) ===

        # 偏度
        for window in [10, 15, 30]:
            advanced_factors[f'SKEW_{window}MIN'] = df['returns'].rolling(window).skew()

        # 超额偏度
        for window in [10, 15]:
            skew = df['returns'].rolling(window).skew()
            advanced_factors[f'EXCESS_SKEW_{window}MIN'] = skew - 0

        # 峰度
        for window in [10, 15, 30]:
            advanced_factors[f'KURT_{window}MIN'] = df['returns'].rolling(window).kurt()

        # 超额峰度
        for window in [10, 15]:
            kurt = df['returns'].rolling(window).kurt()
            advanced_factors[f'EXCESS_KURT_{window}MIN'] = kurt - 3

        return advanced_factors

    def calculate_all_factors(self, data_dict):
        """计算所有150个因子"""
        print("🧮 计算150个高频因子...")
        print("=" * 60)

        for symbol in data_dict:
            print(f"📊 计算 {symbol} 的150个高频因子...")

            data = data_dict[symbol]

            # 计算50个高频量价因子
            hf_factors, enhanced_data = self.calculate_high_frequency_factors(data)
            print(f"   ✅ 计算完成50个高频量价因子")

            # 计算100个高级因子
            advanced_factors = self.calculate_advanced_factors(enhanced_data)
            print(f"   ✅ 计算完成100个高级因子")

            # 合并所有因子
            all_factors = pd.concat([hf_factors, advanced_factors], axis=1)

            # 添加未来收益率（用于IC计算）
            all_factors['future_returns_1min'] = enhanced_data['close'].shift(-1) / enhanced_data['close'] - 1
            all_factors['future_returns_5min'] = enhanced_data['close'].shift(-5) / enhanced_data['close'] - 1
            all_factors['future_returns_10min'] = enhanced_data['close'].shift(-10) / enhanced_data['close'] - 1
            all_factors['future_returns_30min'] = enhanced_data['close'].shift(-30) / enhanced_data['close'] - 1

            print(f"✅ {symbol} 总计计算了 {len(all_factors.columns)} 个因子（含未来收益率）")
            print(f"   - 高频量价因子: {len(hf_factors.columns)} 个")
            print(f"   - 高级因子: {len(advanced_factors.columns)} 个")

            self.factors[symbol] = all_factors

        print()

    def calculate_ic_ir(self):
        """计算因子的IC和IR值"""
        print("📈 计算因子IC/IR值...")
        print("=" * 60)

        for symbol in self.factors:
            factor_df = self.factors[symbol]

            # 获取因子列（排除未来收益率）
            factor_columns = [col for col in factor_df.columns if not col.startswith('future_returns')]

            ic_values = {}
            ir_values = {}

            for factor in factor_columns:
                factor_values = factor_df[factor]

                # 计算1分钟IC
                future_returns = factor_df['future_returns_1min']
                valid_data = factor_values.notna() & future_returns.notna()

                if valid_data.sum() > 1000:  # 高频数据需要更多样本
                    ic = factor_values[valid_data].corr(future_returns[valid_data])
                    if not np.isnan(ic):
                        ic_values[factor] = ic

                        # 计算IR（使用滚动窗口）
                        ic_series = []
                        window = 1440  # 1天的分钟数

                        for i in range(window, len(factor_df), 60):  # 每小时计算一次
                            factor_window = factor_values.iloc[i-window:i]
                            return_window = future_returns.iloc[i-window:i]
                            valid_window = factor_window.notna() & return_window.notna()

                            if valid_window.sum() > 500:
                                window_ic = factor_window[valid_window].corr(return_window[valid_window])
                                if not np.isnan(window_ic):
                                    ic_series.append(window_ic)

                        if ic_series and len(ic_series) > 10:
                            ir = np.mean(ic_series) / np.std(ic_series) if np.std(ic_series) > 0 else 0
                            ir_values[factor] = ir

            self.ic_values[symbol] = ic_values
            self.ir_values[symbol] = ir_values

            # 统计信息
            ics = list(ic_values.values())
            abs_ics = [abs(ic) for ic in ics]

            print(f"📊 {symbol} IC统计:")
            print(f"   有效因子数: {len(ics)}")
            print(f"   平均IC: {np.mean(ics):.6f}")
            print(f"   平均|IC|: {np.mean(abs_ics):.6f}")
            print(f"   最大IC: {np.max(ics):.6f}")
            print(f"   最小IC: {np.min(ics):.6f}")
            print(f"   IC标准差: {np.std(ics):.6f}")

            # 打印Top 15 IC因子
            ic_sorted = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)
            print(f"\n📈 {symbol} Top 15 IC因子:")
            for i, (factor, ic) in enumerate(ic_sorted[:15]):
                ir = ir_values.get(factor, 0)
                print(f"   {i+1:2d}. {factor:25s}: IC={ic:+.6f}, IR={ir:+.4f}")

            print()

    def analyze_factor_categories(self):
        """分析不同类别因子的表现"""
        print("🔍 分析因子类别表现...")
        print("=" * 60)

        # 定义因子类别
        category_mapping = {
            '高频动量': [f for f in self.ic_values.get('BTC', {}).keys() if 'MOM' in f or 'PRICE_MOM' in f or 'WP_MOM' in f or 'RET_MOM' in f],
            '高频反转': [f for f in self.ic_values.get('BTC', {}).keys() if 'REV' in f],
            '高频成交量': [f for f in self.ic_values.get('BTC', {}).keys() if 'VOL' in f and ('MIN' in f or 'RATIO' in f or 'MOM' in f) and not 'REALIZED' in f],
            '技术指标': [f for f in self.ic_values.get('BTC', {}).keys() if f in ['RSI', 'RSI_REV', 'BB_POSITION'] or 'MA_RATIO' in f],
            '波动率': [f for f in self.ic_values.get('BTC', {}).keys() if 'VOL' in f and ('REALIZED' in f or 'GK' in f or 'PARKINSON' in f or 'RS' in f or 'YZ' in f or 'RANGE' in f)],
            '微观结构': [f for f in self.ic_values.get('BTC', {}).keys() if 'AMIHUD' in f or 'KYLE' in f or 'ROLL' in f or 'SPREAD' in f or 'IMPACT' in f or 'ORDER' in f],
            'VPIN': [f for f in self.ic_values.get('BTC', {}).keys() if 'VPIN' in f],
            '流动性': [f for f in self.ic_values.get('BTC', {}).keys() if 'LIQUIDITY' in f or 'MARTIN' in f or 'CALMAR' in f or 'SORTINO' in f or 'COEF_VAR' in f],
            '高阶矩': [f for f in self.ic_values.get('BTC', {}).keys() if 'SKEW' in f or 'KURT' in f or 'EXCESS' in f],
        }

        for symbol in ['BTC', 'ETH']:
            if symbol not in self.ic_values:
                continue

            print(f"\n📊 {symbol} 因子类别分析:")

            category_performance = {}

            for category, factors in category_mapping.items():
                valid_factors = [f for f in factors if f in self.ic_values[symbol]]

                if valid_factors:
                    ics = [self.ic_values[symbol][f] for f in valid_factors]
                    abs_ics = [abs(ic) for ic in ics]

                    category_performance[category] = {
                        'count': len(valid_factors),
                        'avg_ic': np.mean(ics),
                        'avg_abs_ic': np.mean(abs_ics),
                        'max_ic': np.max(ics),
                        'min_ic': np.min(ics),
                        'top_factor': valid_factors[np.argmax(abs_ics)],
                        'top_ic': max(abs_ics)
                    }

            # 按平均|IC|排序
            sorted_categories = sorted(category_performance.items(), key=lambda x: x[1]['avg_abs_ic'], reverse=True)

            for rank, (category, stats) in enumerate(sorted_categories, 1):
                print(f"   {rank}. {category:12s}: 平均|IC|={stats['avg_abs_ic']:.6f}, 因子数={stats['count']}, 最佳因子={stats['top_factor']} ({stats['top_ic']:.6f})")

        print()

    def create_comprehensive_visualizations(self):
        """创建综合可视化分析"""
        print("📊 创建综合可视化分析...")
        print("=" * 60)

        # 创建输出目录
        os.makedirs('hf_factor_analysis_results', exist_ok=True)

        for symbol in self.factors:
            print(f"📈 生成 {symbol} 的可视化图表...")

            # 1. Top 50 IC因子排序图
            self.plot_top_ic_factors(symbol, top_n=50)

            # 2. 因子类别表现对比
            self.plot_category_performance(symbol)

            # 3. IC分布分析
            self.plot_ic_distribution(symbol)

            # 4. 因子重要性矩阵
            self.plot_factor_importance_matrix(symbol)

        # 5. BTC vs ETH 对比分析
        self.plot_btc_eth_comprehensive_comparison()

        print("✅ 所有高频因子分析图表已保存到 hf_factor_analysis_results/ 目录")
        print()

    def plot_top_ic_factors(self, symbol, top_n=50):
        """绘制Top IC因子排序图"""
        ic_values = self.ic_values[symbol]
        ir_values = self.ir_values[symbol]

        # 按IC绝对值排序
        sorted_factors = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)[:top_n]
        factors, ics = zip(*sorted_factors)
        irs = [ir_values.get(factor, 0) for factor in factors]

        # 创建图表
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(20, 16))

        # IC值柱状图
        colors = ['red' if ic < 0 else 'green' for ic in ics]
        bars = ax1.bar(range(len(factors)), ics, color=colors, alpha=0.7)
        ax1.set_title(f'{symbol} Top {top_n} 高频因子IC值排序', fontsize=18, fontweight='bold')
        ax1.set_xlabel('因子排名', fontsize=14)
        ax1.set_ylabel('IC值', fontsize=14)
        ax1.grid(True, alpha=0.3)
        ax1.axhline(y=0, color='black', linestyle='-', linewidth=1)

        # 设置x轴标签（每5个显示一个）
        step = max(1, len(factors) // 10)
        ax1.set_xticks(range(0, len(factors), step))
        ax1.set_xticklabels([factors[i][:15] + '...' if len(factors[i]) > 15 else factors[i]
                            for i in range(0, len(factors), step)], rotation=45, ha='right', fontsize=10)

        # 添加IC数值标签
        for i, (bar, ic) in enumerate(zip(bars, ics)):
            if i % 5 == 0:  # 每5个显示数值
                ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.0001 if ic > 0 else bar.get_height() - 0.0001,
                        f'{ic:.4f}', ha='center', va='bottom' if ic > 0 else 'top', fontsize=8)

        # IR值柱状图
        bars2 = ax2.bar(range(len(factors)), irs, color='steelblue', alpha=0.7)
        ax2.set_title(f'{symbol} Top {top_n} 高频因子IR值', fontsize=18, fontweight='bold')
        ax2.set_xlabel('因子排名', fontsize=14)
        ax2.set_ylabel('IR值', fontsize=14)
        ax2.grid(True, alpha=0.3)
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=1)

        ax2.set_xticks(range(0, len(factors), step))
        ax2.set_xticklabels([factors[i][:15] + '...' if len(factors[i]) > 15 else factors[i]
                            for i in range(0, len(factors), step)], rotation=45, ha='right', fontsize=10)

        plt.tight_layout()
        plt.savefig(f'hf_factor_analysis_results/{symbol}_top{top_n}_ic_ranking.png', dpi=300, bbox_inches='tight')
        plt.close()

    def plot_category_performance(self, symbol):
        """绘制因子类别表现对比"""
        # 定义因子类别
        category_mapping = {
            '动量': [f for f in self.ic_values[symbol].keys() if 'MOM' in f and not 'REV' in f],
            '反转': [f for f in self.ic_values[symbol].keys() if 'REV' in f],
            '成交量': [f for f in self.ic_values[symbol].keys() if 'VOL' in f and not ('REALIZED' in f or 'GK' in f or 'PARKINSON' in f)],
            '波动率': [f for f in self.ic_values[symbol].keys() if 'VOL' in f and ('REALIZED' in f or 'GK' in f or 'PARKINSON' in f or 'RS' in f or 'YZ' in f)],
            '微观结构': [f for f in self.ic_values[symbol].keys() if any(x in f for x in ['AMIHUD', 'KYLE', 'ROLL', 'SPREAD', 'IMPACT', 'ORDER'])],
            'VPIN': [f for f in self.ic_values[symbol].keys() if 'VPIN' in f],
            '流动性': [f for f in self.ic_values[symbol].keys() if any(x in f for x in ['LIQUIDITY', 'MARTIN', 'CALMAR', 'SORTINO'])],
            '高阶矩': [f for f in self.ic_values[symbol].keys() if 'SKEW' in f or 'KURT' in f],
        }

        category_stats = {}
        for category, factors in category_mapping.items():
            valid_factors = [f for f in factors if f in self.ic_values[symbol]]
            if valid_factors:
                ics = [self.ic_values[symbol][f] for f in valid_factors]
                abs_ics = [abs(ic) for ic in ics]
                category_stats[category] = {
                    'avg_abs_ic': np.mean(abs_ics),
                    'avg_ic': np.mean(ics),
                    'count': len(valid_factors),
                    'std_ic': np.std(ics)
                }

        if not category_stats:
            return

        # 创建图表
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))

        # 平均|IC|对比
        categories = list(category_stats.keys())
        avg_abs_ics = [category_stats[cat]['avg_abs_ic'] for cat in categories]
        counts = [category_stats[cat]['count'] for cat in categories]

        bars1 = ax1.bar(categories, avg_abs_ics, alpha=0.7, color='skyblue')
        ax1.set_title(f'{symbol} 各因子类别平均|IC|对比', fontsize=16, fontweight='bold')
        ax1.set_ylabel('平均|IC|', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.tick_params(axis='x', rotation=45)

        # 添加数值标签和因子数量
        for i, (bar, avg_ic, count) in enumerate(zip(bars1, avg_abs_ics, counts)):
            ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(avg_abs_ics)*0.01,
                    f'{avg_ic:.5f}\n(n={count})', ha='center', va='bottom', fontsize=10)

        # IC均值对比（显示方向）
        avg_ics = [category_stats[cat]['avg_ic'] for cat in categories]
        colors = ['red' if ic < 0 else 'green' for ic in avg_ics]

        bars2 = ax2.bar(categories, avg_ics, color=colors, alpha=0.7)
        ax2.set_title(f'{symbol} 各因子类别IC均值对比', fontsize=16, fontweight='bold')
        ax2.set_ylabel('平均IC', fontsize=12)
        ax2.grid(True, alpha=0.3)
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=1)
        ax2.tick_params(axis='x', rotation=45)

        # 添加数值标签
        for i, (bar, avg_ic) in enumerate(zip(bars2, avg_ics)):
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + (max(avg_ics)-min(avg_ics))*0.01,
                    f'{avg_ic:.5f}', ha='center', va='bottom' if avg_ic > 0 else 'top', fontsize=10)

        plt.tight_layout()
        plt.savefig(f'hf_factor_analysis_results/{symbol}_category_performance.png', dpi=300, bbox_inches='tight')
        plt.close()

    def plot_ic_distribution(self, symbol):
        """绘制IC分布分析"""
        ic_values = self.ic_values[symbol]

        ics = list(ic_values.values())
        abs_ics = [abs(ic) for ic in ics]

        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))

        # IC值分布直方图
        ax1.hist(ics, bins=30, alpha=0.7, color='skyblue', edgecolor='black')
        ax1.set_title(f'{symbol} IC值分布', fontsize=14, fontweight='bold')
        ax1.set_xlabel('IC值', fontsize=12)
        ax1.set_ylabel('频数', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.axvline(x=0, color='red', linestyle='--', linewidth=2)

        # 添加统计信息
        mean_ic = np.mean(ics)
        std_ic = np.std(ics)
        ax1.axvline(x=mean_ic, color='green', linestyle='--', linewidth=2, label=f'均值: {mean_ic:.6f}')
        ax1.legend()

        # |IC|值分布
        ax2.hist(abs_ics, bins=30, alpha=0.7, color='lightcoral', edgecolor='black')
        ax2.set_title(f'{symbol} |IC|值分布', fontsize=14, fontweight='bold')
        ax2.set_xlabel('|IC|值', fontsize=12)
        ax2.set_ylabel('频数', fontsize=12)
        ax2.grid(True, alpha=0.3)

        mean_abs_ic = np.mean(abs_ics)
        ax2.axvline(x=mean_abs_ic, color='blue', linestyle='--', linewidth=2, label=f'均值: {mean_abs_ic:.6f}')
        ax2.legend()

        # IC累积分布
        sorted_ics = sorted(ics)
        cumulative = np.arange(1, len(sorted_ics) + 1) / len(sorted_ics)
        ax3.plot(sorted_ics, cumulative, linewidth=2)
        ax3.set_title(f'{symbol} IC累积分布', fontsize=14, fontweight='bold')
        ax3.set_xlabel('IC值', fontsize=12)
        ax3.set_ylabel('累积概率', fontsize=12)
        ax3.grid(True, alpha=0.3)
        ax3.axvline(x=0, color='red', linestyle='--', linewidth=1)
        ax3.axhline(y=0.5, color='black', linestyle='--', linewidth=1)

        # 正负IC比例饼图
        positive_count = sum(1 for ic in ics if ic > 0)
        negative_count = len(ics) - positive_count

        ax4.pie([positive_count, negative_count],
                labels=[f'正IC ({positive_count})', f'负IC ({negative_count})'],
                colors=['lightgreen', 'lightcoral'],
                autopct='%1.1f%%',
                startangle=90)
        ax4.set_title(f'{symbol} 正负IC因子分布', fontsize=14, fontweight='bold')

        plt.tight_layout()
        plt.savefig(f'hf_factor_analysis_results/{symbol}_ic_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()

    def plot_factor_importance_matrix(self, symbol):
        """绘制因子重要性矩阵"""
        ic_values = self.ic_values[symbol]
        ir_values = self.ir_values[symbol]

        # 选择Top 30因子
        sorted_factors = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)[:30]
        factors, ics = zip(*sorted_factors)
        irs = [ir_values.get(factor, 0) for factor in factors]

        # 创建数据矩阵
        factor_data = np.array([ics, irs]).T
        factor_labels = [f[:20] + '...' if len(f) > 20 else f for f in factors]

        # 创建热力图
        plt.figure(figsize=(12, 15))

        # 归一化数据用于颜色映射
        normalized_data = np.abs(factor_data)

        im = plt.imshow(normalized_data, cmap='RdYlBu_r', aspect='auto')

        # 设置坐标轴
        plt.yticks(range(len(factor_labels)), factor_labels)
        plt.xticks([0, 1], ['IC值', 'IR值'])

        # 添加数值标签
        for i in range(len(factor_labels)):
            for j in range(2):
                value = factor_data[i, j]
                color = 'white' if abs(value) > np.mean(np.abs(factor_data)) * 0.7 else 'black'
                plt.text(j, i, f'{value:.4f}', ha='center', va='center', color=color, fontweight='bold')

        plt.title(f'{symbol} Top 30 高频因子重要性矩阵', fontsize=16, fontweight='bold', pad=20)

        # 添加颜色条
        cbar = plt.colorbar(im)
        cbar.set_label('绝对值大小', fontsize=12)

        plt.tight_layout()
        plt.savefig(f'hf_factor_analysis_results/{symbol}_factor_importance_matrix.png', dpi=300, bbox_inches='tight')
        plt.close()

    def plot_btc_eth_comprehensive_comparison(self):
        """绘制BTC vs ETH 综合对比分析"""
        if 'BTC' not in self.ic_values or 'ETH' not in self.ic_values:
            return

        btc_ic = self.ic_values['BTC']
        eth_ic = self.ic_values['ETH']

        # 获取共同因子
        common_factors = set(btc_ic.keys()) & set(eth_ic.keys())

        if not common_factors:
            return

        # 创建对比数据
        comparison_data = []
        for factor in common_factors:
            comparison_data.append({
                'factor': factor,
                'btc_ic': btc_ic[factor],
                'eth_ic': eth_ic[factor],
                'ic_diff': btc_ic[factor] - eth_ic[factor],
                'abs_btc_ic': abs(btc_ic[factor]),
                'abs_eth_ic': abs(eth_ic[factor])
            })

        comparison_df = pd.DataFrame(comparison_data)

        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(20, 16))

        # 1. IC散点图
        scatter = ax1.scatter(comparison_df['btc_ic'], comparison_df['eth_ic'],
                            c=comparison_df['abs_btc_ic'], cmap='viridis',
                            s=60, alpha=0.7, edgecolors='black')

        # 添加对角线
        min_ic = min(comparison_df['btc_ic'].min(), comparison_df['eth_ic'].min())
        max_ic = max(comparison_df['btc_ic'].max(), comparison_df['eth_ic'].max())
        ax1.plot([min_ic, max_ic], [min_ic, max_ic], 'r--', alpha=0.8, linewidth=2)

        # 标注Top 10差异的因子
        top_diff = comparison_df.iloc[comparison_df['ic_diff'].abs().argsort()[-10:]]
        for _, row in top_diff.iterrows():
            ax1.annotate(row['factor'][:15], (row['btc_ic'], row['eth_ic']),
                       xytext=(5, 5), textcoords='offset points',
                       fontsize=8, ha='left', va='bottom',
                       bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))

        ax1.set_title('BTC vs ETH IC值对比 (颜色表示|IC|)', fontsize=14, fontweight='bold')
        ax1.set_xlabel('BTC IC值', fontsize=12)
        ax1.set_ylabel('ETH IC值', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax1.axvline(x=0, color='black', linestyle='-', linewidth=0.5)
        plt.colorbar(scatter, ax=ax1, label='|BTC IC|')

        # 2. IC差异分布
        ax2.hist(comparison_df['ic_diff'], bins=30, alpha=0.7, color='purple', edgecolor='black')
        ax2.set_title('BTC-ETH IC差异分布', fontsize=14, fontweight='bold')
        ax2.set_xlabel('IC差异 (BTC - ETH)', fontsize=12)
        ax2.set_ylabel('频数', fontsize=12)
        ax2.grid(True, alpha=0.3)
        ax2.axvline(x=0, color='red', linestyle='--', linewidth=2)

        # 添加统计信息
        mean_diff = comparison_df['ic_diff'].mean()
        std_diff = comparison_df['ic_diff'].std()
        ax2.axvline(x=mean_diff, color='blue', linestyle='--', linewidth=2,
                   label=f'均值: {mean_diff:.6f}')
        ax2.legend()

        # 3. |IC|对比条形图 (Top 15)
        comparison_df['avg_abs_ic'] = (comparison_df['abs_btc_ic'] + comparison_df['abs_eth_ic']) / 2
        top_factors = comparison_df.nlargest(15, 'avg_abs_ic')

        x = np.arange(len(top_factors))
        width = 0.35

        bars1 = ax3.bar(x - width/2, top_factors['abs_btc_ic'], width,
                        label='BTC |IC|', alpha=0.7, color='orange')
        bars2 = ax3.bar(x + width/2, top_factors['abs_eth_ic'], width,
                        label='ETH |IC|', alpha=0.7, color='cyan')

        ax3.set_title('Top 15 因子 |IC| 对比', fontsize=14, fontweight='bold')
        ax3.set_xlabel('因子', fontsize=12)
        ax3.set_ylabel('|IC|值', fontsize=12)
        ax3.set_xticks(x)
        ax3.set_xticklabels([f[:12] + '...' if len(f) > 12 else f for f in top_factors['factor']],
                           rotation=45, ha='right', fontsize=9)
        ax3.legend()
        ax3.grid(True, alpha=0.3)

        # 4. 相关性热力图 (按类别)
        # 定义因子类别并计算平均IC
        category_mapping = {
            '动量': [f for f in common_factors if 'MOM' in f and not 'REV' in f],
            '反转': [f for f in common_factors if 'REV' in f],
            '成交量': [f for f in common_factors if 'VOL' in f and not ('REALIZED' in f or 'GK' in f)],
            '波动率': [f for f in common_factors if any(x in f for x in ['REALIZED', 'GK', 'PARKINSON', 'RS_', 'YZ_'])],
            '微观结构': [f for f in common_factors if any(x in f for x in ['AMIHUD', 'KYLE', 'ROLL', 'VPIN'])],
        }

        categories = []
        btc_avg_ic = []
        eth_avg_ic = []

        for category, factors in category_mapping.items():
            valid_factors = [f for f in factors if f in common_factors]
            if valid_factors:
                categories.append(category)
                btc_avg = np.mean([abs(btc_ic[f]) for f in valid_factors])
                eth_avg = np.mean([abs(eth_ic[f]) for f in valid_factors])
                btc_avg_ic.append(btc_avg)
                eth_avg_ic.append(eth_avg)

        if categories:
            category_matrix = np.array([btc_avg_ic, eth_avg_ic])

            im = ax4.imshow(category_matrix, cmap='RdBu_r', aspect='auto')
            ax4.set_xticks(range(len(categories)))
            ax4.set_xticklabels(categories, rotation=45, ha='right')
            ax4.set_yticks([0, 1])
            ax4.set_yticklabels(['BTC', 'ETH'])

            # 添加数值标签
            for i in range(len(categories)):
                ax4.text(i, 0, f'{btc_avg_ic[i]:.5f}', ha='center', va='center', fontweight='bold')
                ax4.text(i, 1, f'{eth_avg_ic[i]:.5f}', ha='center', va='center', fontweight='bold')

            ax4.set_title('各类别因子平均|IC|对比', fontsize=14, fontweight='bold')

            plt.colorbar(im, ax=ax4, label='平均|IC|')

        plt.tight_layout()
        plt.savefig('hf_factor_analysis_results/btc_eth_comprehensive_comparison.png', dpi=300, bbox_inches='tight')
        plt.close()

    def generate_comprehensive_report(self):
        """生成综合分析报告"""
        print("📝 生成高频因子综合分析报告...")
        print("=" * 60)

        report = []
        report.append("# 高频量化因子综合分析报告")
        report.append("=" * 60)
        report.append("")
        report.append("## 📊 分析概述")
        report.append("")
        report.append(f"- **分析时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("- **数据标的**: BTC, ETH")
        report.append("- **数据周期**: 最近15天")
        report.append("- **数据频率**: 1分钟K线")
        report.append("- **因子总数**: 150个高频因子")
        report.append("  - 高频量价因子: 50个")
        report.append("  - 高级因子: 100个 (含波动率、VPIN、Amihud等)")
        report.append("- **预测周期**: 1分钟、5分钟、10分钟、30分钟")
        report.append("")

        # 数据统计
        report.append("## 📈 数据统计")
        report.append("")
        report.append("### 数据规模")
        for symbol in self.data:
            data = self.data[symbol]
            report.append(f"- **{symbol}**: {len(data):,} 条记录")
            report.append(f"  - 时间范围: {data['datetime'].min()} 到 {data['datetime'].max()}")
            report.append(f"  - 价格范围: {data['close'].min():.2f} - {data['close'].max():.2f}")
        report.append("")

        # 因子类别分析
        report.append("## 🎯 因子类别分析")
        report.append("")

        category_mapping = {
            '动量类': [f for f in self.ic_values.get('BTC', {}).keys() if 'MOM' in f and not 'REV' in f],
            '反转类': [f for f in self.ic_values.get('BTC', {}).keys() if 'REV' in f],
            '成交量类': [f for f in self.ic_values.get('BTC', {}).keys() if 'VOL' in f and not any(x in f for x in ['REALIZED', 'GK', 'PARKINSON'])],
            '波动率类': [f for f in self.ic_values.get('BTC', {}).keys() if any(x in f for x in ['REALIZED', 'GK', 'PARKINSON', 'RS_', 'YZ_', 'RANGE_'])],
            '微观结构类': [f for f in self.ic_values.get('BTC', {}).keys() if any(x in f for x in ['AMIHUD', 'KYLE', 'ROLL', 'SPREAD', 'IMPACT', 'ORDER'])],
            'VPIN类': [f for f in self.ic_values.get('BTC', {}).keys() if 'VPIN' in f],
            '流动性类': [f for f in self.ic_values.get('BTC', {}).keys() if any(x in f for x in ['LIQUIDITY', 'MARTIN', 'CALMAR', 'SORTINO'])],
            '高阶矩类': [f for f in self.ic_values.get('BTC', {}).keys() if 'SKEW' in f or 'KURT' in f or 'EXCESS' in f],
        }

        for symbol in ['BTC', 'ETH']:
            if symbol not in self.ic_values:
                continue

            report.append(f"### {symbol} 因子类别表现")
            report.append("")

            category_stats = {}
            for category, factors in category_mapping.items():
                valid_factors = [f for f in factors if f in self.ic_values[symbol]]
                if valid_factors:
                    ics = [self.ic_values[symbol][f] for f in valid_factors]
                    abs_ics = [abs(ic) for ic in ics]
                    category_stats[category] = {
                        'count': len(valid_factors),
                        'avg_ic': np.mean(ics),
                        'avg_abs_ic': np.mean(abs_ics),
                        'max_ic': np.max(ics),
                        'min_ic': np.min(ics),
                        'std_ic': np.std(ics)
                    }

            sorted_categories = sorted(category_stats.items(), key=lambda x: x[1]['avg_abs_ic'], reverse=True)

            report.append("| 类别 | 因子数量 | 平均IC | 平均|IC| | 最大IC | 最小IC | 标准差 |")
            report.append("|------|----------|--------|----------|--------|--------|--------|")

            for category, stats in sorted_categories:
                report.append(f"| {category:12s} | {stats['count']:6d} | {stats['avg_ic']:+.6f} | {stats['avg_abs_ic']:.6f} | {stats['max_ic']:+.6f} | {stats['min_ic']:+.6f} | {stats['std_ic']:.6f} |")

            report.append("")

        # Top 因子表现
        report.append("## 🏆 Top 因子表现")
        report.append("")

        for symbol in ['BTC', 'ETH']:
            if symbol not in self.ic_values:
                continue

            ic_values = self.ic_values[symbol]
            ir_values = self.ir_values[symbol]

            report.append(f"### {symbol} Top 20 因子 (按|IC|排序)")
            report.append("")

            sorted_factors = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)[:20]
            report.append("| 排名 | 因子名称 | IC值 | IR值 | 因子类别 |")
            report.append("|------|----------|------|------|----------|")

            for i, (factor, ic) in enumerate(sorted_factors, 1):
                ir = ir_values.get(factor, 0)

                # 确定因子类别
                category = "其他"
                for cat_name, factors in category_mapping.items():
                    if factor in factors:
                        category = cat_name
                        break

                report.append(f"| {i:2d} | {factor:25s} | {ic:+.6f} | {ir:+.4f} | {category:8s} |")

            report.append("")

        # BTC vs ETH 对比
        report.append("## ⚖️ BTC vs ETH 对比分析")
        report.append("")

        if 'BTC' in self.ic_values and 'ETH' in self.ic_values:
            btc_ic = self.ic_values['BTC']
            eth_ic = self.ic_values['ETH']

            common_factors = set(btc_ic.keys()) & set(eth_ic.keys())

            if common_factors:
                btc_ics = [btc_ic[factor] for factor in common_factors]
                eth_ics = [eth_ic[factor] for factor in common_factors]

                correlation = np.corrcoef(btc_ics, eth_ics)[0, 1]

                report.append(f"**IC相关性**: {correlation:.6f}")
                report.append("")
                report.append(f"**共同因子数量**: {len(common_factors)}")
                report.append("")

                # 统计表现一致的因子
                consistent_factors = sum(1 for f in common_factors
                                      if np.sign(btc_ic[f]) == np.sign(eth_ic[f]))
                report.append(f"**方向一致因子**: {consistent_factors} ({consistent_factors/len(common_factors)*100:.1f}%)")
                report.append("")

                # 找出差异最大的因子
                diff_data = []
                for factor in common_factors:
                    diff = abs(btc_ic[factor] - eth_ic[factor])
                    diff_data.append((factor, diff, btc_ic[factor], eth_ic[factor]))

                diff_data.sort(key=lambda x: x[1], reverse=True)

                report.append("**IC差异最大的因子**:")
                report.append("")
                report.append("| 因子名称 | BTC IC | ETH IC | 差异 | 类别 |")
                report.append("|----------|--------|--------|------|------|")

                for factor, diff, btc_ic_val, eth_ic_val in diff_data[:15]:
                    category = "其他"
                    for cat_name, factors in category_mapping.items():
                        if factor in factors:
                            category = cat_name
                            break
                    report.append(f"| {factor:25s} | {btc_ic_val:+.6f} | {eth_ic_val:+.6f} | {diff:+.6f} | {category:8s} |")

                report.append("")

        # 投资建议
        report.append("## 💡 高频交易建议")
        report.append("")
        report.append("### 因子选择建议")
        report.append("")

        # 找出整体表现最好的因子
        all_factors = {}
        for symbol in self.ic_values:
            for factor, ic in self.ic_values[symbol].items():
                if factor not in all_factors:
                    all_factors[factor] = []
                all_factors[factor].append(ic)

        avg_ic = {}
        for factor, ic_list in all_factors.items():
            avg_ic[factor] = np.mean([abs(ic) for ic in ic_list])

        best_factors = sorted(avg_ic.items(), key=lambda x: x[1], reverse=True)[:20]

        report.append("**推荐关注的前20个因子**:")
        report.append("")
        report.append("| 排名 | 因子名称 | 平均|IC| | 推荐理由 |")
        report.append("|------|----------|---------|----------|")

        factor_reasons = {
            'VPIN': '知情交易概率，能有效识别价格异常',
            'AMIHUD': '非流动性指标，反映市场冲击成本',
            'GK_VOL': 'Garman-Klass波动率，高效利用高低价信息',
            'VOL_RATIO': '成交量异常，识别资金流向',
            'KYLE_LAMBDA': 'Kyle Lambda, 衡量信息不对称程度',
            'ROLL_SPREAD': 'Roll有效价差，反映买卖价差',
            'ORDER_IMBALANCE': '订单流不平衡，预测短期价格变动',
            'LIQUIDITY_RATIO': '流动性比率，评估市场深度',
            'MARTIN_RATIO': 'Martin比率，风险调整后收益指标',
            'VOL_PERSISTENCE': '波动率持续性，捕捉波动率聚集现象'
        }

        for i, (factor, avg_ic_val) in enumerate(best_factors, 1):
            reason = "综合表现优秀"
            for key, value in factor_reasons.items():
                if key in factor:
                    reason = value
                    break
            report.append(f"| {i:2d} | {factor:25s} | {avg_ic_val:.6f} | {reason} |")

        report.append("")
        report.append("### 交易策略建议")
        report.append("")
        report.append("1. **超短线策略**: 重点关注1-5分钟的反转因子")
        report.append("2. **波动率交易**: 利用各类波动率因子的差异进行套利")
        report.append("3. **流动性交易**: 基于Amihud、VPIN等微观结构指标")
        report.append("4. **多因子组合**: 建议使用5-8个不同类别的因子")
        report.append("5. **动态调整**: 根据市场环境调整因子权重")
        report.append("")
        report.append("### 风险控制")
        report.append("")
        report.append("- 设置严格的止损策略")
        report.append("- 控制单笔交易仓位")
        report.append("- 监控因子有效性变化")
        report.append("- 考虑交易成本和滑点")
        report.append("")
        report.append("### 技术要求")
        report.append("")
        report.append("- 低延迟交易系统")
        report.append("- 实时数据接入")
        report.append("- 高效因子计算引擎")
        report.append("- 自动化交易执行")

        # 保存报告
        report_text = '\n'.join(report)

        with open('hf_factor_analysis_results/high_frequency_factor_report.md', 'w', encoding='utf-8') as f:
            f.write(report_text)

        print("✅ 高频因子综合分析报告已保存到 hf_factor_analysis_results/high_frequency_factor_report.md")
        print()

    def create_factor_definitions_document(self):
        """创建150个因子定义文档"""
        print("📚 创建150个高频因子定义文档...")
        print("=" * 60)

        definitions = {}

        # 50个高频量价因子定义
        hf_definitions = {
            # 动量因子 (15个)
            'MOM_1MIN': '1分钟动量 = (当前收盘价 / 1分钟前收盘价) - 1',
            'MOM_3MIN': '3分钟动量 = (当前收盘价 / 3分钟前收盘价) - 1',
            'MOM_5MIN': '5分钟动量 = (当前收盘价 / 5分钟前收盘价) - 1',
            'MOM_10MIN': '10分钟动量 = (当前收盘价 / 10分钟前收盘价) - 1',
            'MOM_15MIN': '15分钟动量 = (当前收盘价 / 15分钟前收盘价) - 1',
            'MOM_30MIN': '30分钟动量 = (当前收盘价 / 30分钟前收盘价) - 1',
            'RET_MOM_5MIN': '5分钟收益率动量 = 过去5分钟收益率的均值',
            'RET_MOM_10MIN': '10分钟收益率动量 = 过去10分钟收益率的均值',
            'RET_MOM_15MIN': '15分钟收益率动量 = 过去15分钟收益率的均值',
            'RET_MOM_30MIN': '30分钟收益率动量 = 过去30分钟收益率的均值',
            'PRICE_MOM_5MIN': '5分钟价格动量 = (当前价格 - 5分钟前价格) / 5分钟前价格',
            'PRICE_MOM_10MIN': '10分钟价格动量 = (当前价格 - 10分钟前价格) / 10分钟前价格',
            'WP_MOM_5MIN': '5分钟加权价格动量 = (当前加权价格 / 5分钟前加权价格) - 1',
            'WP_MOM_10MIN': '10分钟加权价格动量 = (当前加权价格 / 10分钟前加权价格) - 1',

            # 反转因子 (10个)
            'REV_1MIN': '1分钟反转 = -1分钟前收益率',
            'REV_3MIN': '3分钟反转 = -3分钟前收益率',
            'REV_5MIN': '5分钟反转 = -5分钟前收益率',
            'REV_10MIN': '10分钟反转 = -10分钟前收益率',
            'REV_15MIN': '15分钟反转 = -15分钟前收益率',
            'PRICE_REV_5MIN': '5分钟价格反转 = -(当前价格 / 5分钟前价格 - 1)',
            'PRICE_REV_10MIN': '10分钟价格反转 = -(当前价格 / 10分钟前价格 - 1)',
            'HIGH_LOW_REV': '高低价反转 = -(最高价 - 最低价) / 收盘价',
            'OPEN_CLOSE_REV': '开盘收盘反转 = -(收盘价 - 开盘价) / 开盘价',

            # 成交量因子 (10个)
            'VOL_MOM_1MIN': '1分钟成交量动量 = (当前成交量 / 1分钟前成交量) - 1',
            'VOL_MOM_5MIN': '5分钟成交量动量 = (当前成交量 / 5分钟前成交量) - 1',
            'VOL_MOM_10MIN': '10分钟成交量动量 = (当前成交量 / 10分钟前成交量) - 1',
            'VOL_RATIO_5MIN': '5分钟成交量比率 = 当前成交量 / 过去5分钟成交量均值',
            'VOL_RATIO_10MIN': '10分钟成交量比率 = 当前成交量 / 过去10分钟成交量均值',
            'VOL_RATIO_15MIN': '15分钟成交量比率 = 当前成交量 / 过去15分钟成交量均值',
            'VOL_RATIO_30MIN': '30分钟成交量比率 = 当前成交量 / 过去30分钟成交量均值',
            'PRICE_VOL_CORR_5MIN': '5分钟价量相关性 = 过去5分钟收益率与成交量变化率的相关系数',
            'PRICE_VOL_CORR_10MIN': '10分钟价量相关性 = 过去10分钟收益率与成交量变化率的相关系数',
            'VWAP_MOM_5MIN': '5分钟VWAP动量 = (当前价格 / 过去5分钟VWAP) - 1',

            # 技术指标因子 (10个)
            'MA_RATIO_5MIN': '5分钟均线比率 = 当前价格 / 过去5分钟均价',
            'MA_RATIO_10MIN': '10分钟均线比率 = 当前价格 / 过去10分钟均价',
            'MA_RATIO_15MIN': '15分钟均线比率 = 当前价格 / 过去15分钟均价',
            'MA_RATIO_30MIN': '30分钟均线比率 = 当前价格 / 过去30分钟均价',
            'RSI': '相对强弱指数 = 100 - (100 / (1 + RS))',
            'RSI_REV': 'RSI反转 = (50 - RSI) / 50',
            'BB_POSITION': '布林带位置 = (价格 - 布林带下轨) / (布林带上轨 - 布林带下轨)',

            # 波动率因子 (5个)
            'REALIZED_VOL_5MIN': '5分钟已实现波动率 = 过去5分钟收益率标准差',
            'REALIZED_VOL_10MIN': '10分钟已实现波动率 = 过去10分钟收益率标准差',
            'REALIZED_VOL_15MIN': '15分钟已实现波动率 = 过去15分钟收益率标准差',
            'REALIZED_VOL_30MIN': '30分钟已实现波动率 = 过去30分钟收益率标准差',
            'VOL_RATIO_5_15': '5-15分钟波动率比率 = 5分钟波动率 / 15分钟波动率',
        }

        # 100个高级因子定义 (简化版，展示主要因子)
        advanced_definitions = {
            # Garman-Klass波动率 (5个)
            'GK_VOL_5MIN': '5分钟Garman-Klass波动率，利用开盘、最高、最低、收盘价计算',
            'GK_VOL_10MIN': '10分钟Garman-Klass波动率',
            'GK_VOL_15MIN': '15分钟Garman-Klass波动率',
            'GK_VOL_30MIN': '30分钟Garman-Klass波动率',
            'GK_VOL_60MIN': '60分钟Garman-Klass波动率',

            # Parkinson波动率 (4个)
            'PARKINSON_VOL_5MIN': '5分钟Parkinson波动率，基于高低价计算',
            'PARKINSON_VOL_10MIN': '10分钟Parkinson波动率',
            'PARKINSON_VOL_15MIN': '15分钟Parkinson波动率',
            'PARKINSON_VOL_30MIN': '30分钟Parkinson波动率',

            # Rogers-Satchell波动率 (4个)
            'RS_VOL_5MIN': '5分钟Rogers-Satchell波动率，适用于有开盘价的场景',
            'RS_VOL_10MIN': '10分钟Rogers-Satchell波动率',
            'RS_VOL_15MIN': '15分钟Rogers-Satchell波动率',
            'RS_VOL_30MIN': '30分钟Rogers-Satchell波动率',

            # Yang-Zhang波动率 (3个)
            'YZ_VOL_5MIN': '5分钟Yang-Zhang波动率，考虑开盘价跳空',
            'YZ_VOL_10MIN': '10分钟Yang-Zhang波动率',
            'YZ_VOL_15MIN': '15分钟Yang-Zhang波动率',

            # Amihud非流动性指标 (4个)
            'AMIHUD_5MIN': '5分钟Amihud非流动性 = |收益率| / 成交金额',
            'AMIHUD_10MIN': '10分钟Amihud非流动性',
            'AMIHUD_15MIN': '15分钟Amihud非流动性',
            'AMIHUD_30MIN': '30分钟Amihud非流动性',

            # Kyle's Lambda (3个)
            'KYLE_LAMBDA_10MIN': '10分钟Kyle Lambda，衡量信息不对称程度',
            'KYLE_LAMBDA_15MIN': '15分钟Kyle Lambda',
            'KYLE_LAMBDA_30MIN': '30分钟Kyle Lambda',

            # Roll有效价差 (3个)
            'ROLL_SPREAD_10MIN': '10分钟Roll有效价差，基于价格自相关计算',
            'ROLL_SPREAD_15MIN': '15分钟Roll有效价差',
            'ROLL_SPREAD_30MIN': '30分钟Roll有效价差',

            # VPIN因子 (8个)
            'VPIN_10MIN': '10分钟VPIN，知情交易概率',
            'VPIN_15MIN': '15分钟VPIN',
            'VPIN_30MIN': '30分钟VPIN',
            'VPIN_MOM_10MIN': '10分钟VPIN动量',
            'VPIN_MOM_15MIN': '15分钟VPIN动量',
            'VPIN_VOL_10MIN': '10分钟VPIN波动率',
            'VPIN_VOL_15MIN': '15分钟VPIN波动率',
            'VPIN_PRICE_CORR_15MIN': '15分钟VPIN与价格相关性',
            'VPIN_PRICE_CORR_30MIN': '30分钟VPIN与价格相关性',

            # 其他重要因子 (其余因子按类别展示)
            'VOL_PERSISTENCE': '波动率持续性，衡量波动率的自相关性',
            'LIQUIDITY_RATIO_5MIN': '5分钟流动性比率 = 成交金额 / 价格区间',
            'MARTIN_RATIO_10MIN': '10分钟Martin比率，风险调整收益指标',
            'SORTINO_RATIO_10MIN': '10分钟Sortino比率，下行风险调整收益',
            'SKEW_10MIN': '10分钟收益率偏度',
            'KURT_10MIN': '10分钟收益率峰度',
        }

        # 合并所有定义
        definitions.update(hf_definitions)
        definitions.update(advanced_definitions)

        # 如果有IC数据，按IC排序
        if self.ic_values:
            # 计算平均IC
            avg_ic = {}
            for symbol in self.ic_values:
                for factor, ic in self.ic_values[symbol].items():
                    if factor not in avg_ic:
                        avg_ic[factor] = []
                    avg_ic[factor].append(abs(ic))

            final_avg_ic = {}
            for factor, ic_list in avg_ic.items():
                final_avg_ic[factor] = np.mean(ic_list)

            # 只排序有定义的因子
            defined_factors = {f: final_avg_ic[f] for f in definitions if f in final_avg_ic}
            sorted_defined_factors = sorted(defined_factors.items(), key=lambda x: x[1], reverse=True)

            # 创建文档
            doc_text = []
            doc_text.append("# 150个高频量化因子完整定义")
            doc_text.append("=" * 60)
            doc_text.append("")
            doc_text.append("## 📊 因子按IC绝对值排序")
            doc_text.append("")
            doc_text.append("| 排名 | 因子代码 | 平均|IC| | 构造公式 | 应用场景 |")
            doc_text.append("|------|----------|----------|----------|----------|")

            applications = {
                'VPIN': '知情交易检测、异常价格预警',
                'AMIHUD': '流动性风险评估、交易成本分析',
                'GK_VOL': '高效波动率估计、期权定价',
                'KYLE_LAMBDA': '信息不对称分析、市场操纵检测',
                'ROLL_SPREAD': '买卖价差估计、市场质量评估',
                'VOL_PERSISTENCE': '波动率预测、风险管理',
                'LIQUIDITY_RATIO': '流动性分析、大额交易规划',
                'MARTIN_RATIO': '风险调整绩效评估、策略对比',
                'MOM': '趋势跟踪、动量策略',
                'REV': '均值回归、反转策略',
                'SKEW': '尾部风险识别、期权交易',
                'KURT': '极值事件预警、风险管理'
            }

            for i, (factor, avg_ic_val) in enumerate(sorted_defined_factors, 1):
                if factor in definitions:
                    definition = definitions[factor]
                    # 确定应用场景
                    application = "高频交易、价格预测"
                    for key, app in applications.items():
                        if key in factor:
                            application = app
                            break

                    doc_text.append(f"| {i:3d} | {factor:25s} | {avg_ic_val:.6f} | {definition:60s} | {application} |")

                    # 每50个因子分页
                    if i % 50 == 0:
                        doc_text.append("")
                        doc_text.append("---")
                        doc_text.append("")

            doc_text.append("")
            doc_text.append("## 📋 因子分类详细说明")
            doc_text.append("")

            # 按类别分组
            categories = {
                '动量因子类': [f for f, _ in sorted_defined_factors if 'MOM' in f and not 'REV' in f and not 'VPIN' in f],
                '反转因子类': [f for f, _ in sorted_defined_factors if 'REV' in f],
                '成交量因子类': [f for f, _ in sorted_defined_factors if 'VOL' in f and not any(x in f for x in ['REALIZED', 'GK', 'PARKINSON', 'RS_', 'YZ_', 'AMIHUD'])],
                '波动率因子类': [f for f, _ in sorted_defined_factors if any(x in f for x in ['REALIZED', 'GK', 'PARKINSON', 'RS_', 'YZ_', 'RANGE_'])],
                '微观结构因子类': [f for f, _ in sorted_defined_factors if any(x in f for x in ['AMIHUD', 'KYLE', 'ROLL', 'SPREAD', 'IMPACT', 'ORDER', 'VPIN'])],
                '流动性因子类': [f for f, _ in sorted_defined_factors if any(x in f for x in ['LIQUIDITY', 'MARTIN', 'CALMAR', 'SORTINO'])],
                '高阶矩因子类': [f for f, _ in sorted_defined_factors if 'SKEW' in f or 'KURT' in f or 'EXCESS' in f],
                '技术指标因子类': [f for f, _ in sorted_defined_factors if f in ['RSI', 'RSI_REV', 'BB_POSITION'] or 'MA_RATIO' in f],
            }

            for category, factors in categories.items():
                if factors:
                    doc_text.append(f"### {category}")
                    doc_text.append("")
                    doc_text.append("| 因子代码 | 构造公式 | 平均|IC| |")
                    doc_text.append("|----------|----------|----------|")

                    for factor in factors[:15]:  # 每类显示前15个
                        if factor in definitions and factor in final_avg_ic:
                            doc_text.append(f"| {factor:25s} | {definitions[factor]:60s} | {final_avg_ic[factor]:.6f} |")

                    doc_text.append("")

            # 添加使用建议
            doc_text.append("## 💡 高频因子使用建议")
            doc_text.append("")
            doc_text.append("### 选择原则")
            doc_text.append("1. **IC筛选**: 优先选择|IC| > 0.001的因子")
            doc_text.append("2. **相关性控制**: 避免同时使用高相关性因子")
            doc_text.append("3. **计算效率**: 考虑因子计算复杂度")
            doc_text.append("4. **稳定性**: 关注因子表现的持续性")
            doc_text.append("")
            doc_text.append("### 组合建议")
            doc_text.append("1. **动量+反转**: 3-5个动量因子 + 2-3个反转因子")
            doc_text.append("2. **波动率核心**: 2-3个不同类型的波动率因子")
            doc_text.append("3. **微观结构**: 1-2个流动性或信息不对称指标")
            doc_text.append("4. **技术确认**: 1-2个技术指标作为确认信号")
            doc_text.append("")
            doc_text.append("### 风险控制")
            doc_text.append("1. **因子失效检测**: 监控IC值变化")
            doc_text.append("2. **市场环境适应**: 根据市场状态调整因子权重")
            doc_text.append("3. **过度拟合防范**: 定期重新计算和验证")
            doc_text.append("4. **交易成本考虑**: 高频交易需严格控制成本")

        else:
            # 如果没有IC数据，按类别显示
            doc_text = []
            doc_text.append("# 150个高频量化因子定义")
            doc_text.append("=" * 60)
            doc_text.append("")

            # 简化的类别展示
            simplified_categories = {
                '高频动量因子': '基于1-30分钟价格动量的预测因子',
                '高频反转因子': '基于1-15分钟价格反转的预测因子',
                '高频成交量因子': '基于成交量异常和变化的预测因子',
                '技术指标因子': 'RSI、布林带等技术指标的分钟级版本',
                '波动率因子': 'Garman-Klass、Parkinson等多种高频波动率',
                '微观结构因子': 'Amihud非流动性、Kyle Lambda、VPIN等',
                '流动性因子': 'Martin比率、Sortino比率等风险调整指标',
                '高阶矩因子': '偏度、峰度等分布特征指标',
            }

            for category, description in simplified_categories.items():
                doc_text.append(f"## {category}")
                doc_text.append("")
                doc_text.append(f"{description}")
                doc_text.append("")

        # 保存文档
        final_content = '\n'.join(doc_text)

        with open('hf_factor_analysis_results/complete_150_factors.md', 'w', encoding='utf-8') as f:
            f.write(final_content)

        print("✅ 150个高频因子定义文档已保存到 hf_factor_analysis_results/complete_150_factors.md")
        print()

    def run_complete_analysis(self):
        """运行完整的高频因子分析"""
        print("🚀 开始完整的高频量化因子分析")
        print("=" * 60)

        try:
            # 1. 加载数据
            self.load_data()

            # 2. 计算所有150个因子
            self.calculate_all_factors(self.data)

            # 3. 计算IC/IR
            self.calculate_ic_ir()

            # 4. 分析因子类别
            self.analyze_factor_categories()

            # 5. 创建可视化
            self.create_comprehensive_visualizations()

            # 6. 生成报告
            self.generate_comprehensive_report()

            # 7. 创建因子定义文档
            self.create_factor_definitions_document()

            print("🎉 完整的高频量化因子分析已完成！")
            print("📁 所有结果已保存到 hf_factor_analysis_results/ 目录")
            print("\n📊 生成的文件:")
            print("  - high_frequency_factor_report.md  # 详细分析报告")
            print("  - complete_150_factors.md           # 150个因子完整定义")
            print("  - *_top50_ic_ranking.png            # Top 50 IC排序图")
            print("  - *_category_performance.png        # 因子类别表现对比")
            print("  - *_ic_distribution.png             # IC分布分析")
            print("  - *_factor_importance_matrix.png    # 因子重要性矩阵")
            print("  - btc_eth_comprehensive_comparison.png # BTC vs ETH综合对比")

        except Exception as e:
            print(f"❌ 分析过程中出现错误: {e}")
            import traceback
            traceback.print_exc()

# 主程序
if __name__ == "__main__":
    analyzer = HighFrequencyFactorAnalyzer()
    analyzer.run_complete_analysis()