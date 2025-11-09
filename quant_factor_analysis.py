#!/usr/bin/env python3
"""
Qlib框架下的50个经典量价因子分析系统
使用BTC和ETH过去3个月的1分钟K线数据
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
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import plotly.offline as pyo

# 设置中文字体和样式
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
sns.set_style("whitegrid")
sns.set_palette("husl")

class QuantFactorAnalyzer:
    """量化因子分析系统"""

    def __init__(self):
        self.data = {}
        self.factors = {}
        self.factor_returns = {}
        self.ic_values = {}
        self.ir_values = {}
        self.factor_correlations = {}
        self.train_data = {}
        self.test_data = {}

    def load_data(self):
        """加载BTC和ETH数据"""
        print("🚀 加载BTC和ETH数据...")
        print("=" * 60)

        for symbol in ['BTC', 'ETH']:
            print(f"📊 加载 {symbol} 数据...")

            # 加载所有数据
            base_path = f"data/binance/spot/{symbol}"
            files = sorted([f for f in os.listdir(base_path) if f.endswith('.csv')])

            all_data = []
            for file in files:
                file_path = os.path.join(base_path, file)
                try:
                    df = pd.read_csv(file_path)
                    df['symbol'] = symbol
                    all_data.append(df)
                except Exception as e:
                    print(f"❌ 读取 {file} 失败: {e}")

            if all_data:
                # 合并数据
                symbol_data = pd.concat(all_data, ignore_index=True)
                # 修复时间格式问题
                symbol_data['datetime'] = pd.to_datetime(symbol_data['datetime'], format='mixed')
                symbol_data = symbol_data.sort_values('datetime').reset_index(drop=True)

                print(f"✅ {symbol} 数据加载完成: {len(symbol_data):,} 条记录")
                print(f"   时间范围: {symbol_data['datetime'].min()} 到 {symbol_data['datetime'].max()}")
                print(f"   价格范围: {symbol_data['close'].min():.2f} - {symbol_data['close'].max():.2f}")

                self.data[symbol] = symbol_data

            else:
                print(f"❌ {symbol} 数据加载失败")

        print()

    def split_data(self):
        """按2:1比例划分训练集和预测集"""
        print("🔪 按2:1比例划分训练集和预测集...")
        print("=" * 60)

        for symbol in self.data:
            symbol_data = self.data[symbol].copy()

            # 计算分割点（2/3处）
            split_idx = int(len(symbol_data) * 2/3)

            # 按时间顺序分割
            train_df = symbol_data.iloc[:split_idx].copy()
            test_df = symbol_data.iloc[split_idx:].copy()

            print(f"📊 {symbol} 数据分割:")
            print(f"   训练集: {len(train_df):,} 条 ({train_df['datetime'].min()} 到 {train_df['datetime'].max()})")
            print(f"   预测集: {len(test_df):,} 条 ({test_df['datetime'].min()} 到 {test_df['datetime'].max()})")

            self.train_data[symbol] = train_df
            self.test_data[symbol] = test_df

        print()

    def calculate_basic_indicators(self, df):
        """计算基础技术指标"""
        df = df.copy()

        # 价格相关指标
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))
        df['high_low_pct'] = (df['high'] - df['low']) / df['close']
        df['close_open_pct'] = (df['close'] - df['open']) / df['open']
        df['volume_price_trend'] = df['volume'] * df['returns']

        # 移动平均线
        for window in [5, 10, 20, 30, 60]:
            df[f'ma_{window}'] = df['close'].rolling(window).mean()
            df[f'close_ma_{window}_ratio'] = df['close'] / df[f'ma_{window}']
            df[f'price_distance_ma_{window}'] = (df['close'] - df[f'ma_{window}']) / df[f'ma_{window}']

        # 波动率指标
        for window in [5, 10, 20]:
            df[f'volatility_{window}'] = df['returns'].rolling(window).std()
            df[f'volatility_ma_{window}'] = df[f'volatility_{window}'].rolling(window).mean()

        # 成交量指标
        for window in [5, 10, 20]:
            df[f'volume_ma_{window}'] = df['volume'].rolling(window).mean()
            df[f'volume_ratio_{window}'] = df['volume'] / df[f'volume_ma_{window}']
            df[f'volume_std_{window}'] = df['volume'].rolling(window).std()

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))

        # MACD
        exp1 = df['close'].ewm(span=12).mean()
        exp2 = df['close'].ewm(span=26).mean()
        df['macd'] = exp1 - exp2
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        df['macd_histogram'] = df['macd'] - df['macd_signal']

        # 布林带
        df['bb_middle'] = df['close'].rolling(window=20).mean()
        bb_std = df['close'].rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + 2 * bb_std
        df['bb_lower'] = df['bb_middle'] - 2 * bb_std
        df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])

        return df

    def calculate_momentum_factors(self, df):
        """计算动量因子"""
        df = df.copy()

        # 价格动量
        for period in [1, 3, 5, 10, 20, 60]:
            df[f'momentum_{period}'] = df['close'] / df['close'].shift(period) - 1
            df[f'momentum_ma_{period}'] = df[f'momentum_{period}'].rolling(window=5).mean()

        # 收益率动量
        for period in [5, 10, 20]:
            df[f'return_momentum_{period}'] = df['returns'].rolling(window=period).mean()
            df[f'return_momentum_ma_{period}'] = df[f'return_momentum_{period}'].rolling(window=5).mean()

        # 成交量加权价格动量
        for period in [5, 10, 20]:
            vwap = (df['close'] * df['volume']).rolling(window=period).sum() / df['volume'].rolling(window=period).sum()
            df[f'vwap_momentum_{period}'] = df['close'] / vwap - 1

        return df

    def calculate_reversal_factors(self, df):
        """计算反转因子"""
        df = df.copy()

        # 短期反转
        for period in [1, 2, 3, 5]:
            df[f'reversal_{period}'] = -df['returns'].shift(period)
            df[f'reversal_ma_{period}'] = df[f'reversal_{period}'].rolling(window=3).mean()

        # 长期反转
        for period in [10, 20, 60]:
            df[f'long_reversal_{period}'] = -df['close'] / df['close'].shift(period) + 1

        # 相对强弱反转
        df['rsi_reversal'] = (50 - df['rsi']) / 50

        # 布林带反转
        df['bb_reversal'] = (df['bb_middle'] - df['close']) / (df['bb_upper'] - df['bb_lower'])

        return df

    def calculate_volume_factors(self, df):
        """计算成交量因子"""
        df = df.copy()

        # 成交量动量
        for period in [1, 5, 10, 20]:
            df[f'volume_momentum_{period}'] = df['volume'] / df['volume'].shift(period) - 1

        # 成交量变化率
        df['volume_change'] = df['volume'].pct_change()
        for window in [5, 10, 20]:
            df[f'volume_change_std_{window}'] = df['volume_change'].rolling(window).std()

        # 价量相关性
        for window in [5, 10, 20]:
            df[f'price_volume_corr_{window}'] = df['returns'].rolling(window).corr(df['volume_change'])

        # 成交量加权价格
        for window in [5, 10, 20]:
            vwap = (df['close'] * df['volume']).rolling(window).sum() / df['volume'].rolling(window).sum()
            df[f'vwap_ratio_{window}'] = df['close'] / vwap

        # 量比异常
        for window in [20]:
            volume_mean = df['volume'].rolling(window).mean()
            volume_std = df['volume'].rolling(window).std()
            df[f'volume_zscore_{window}'] = (df['volume'] - volume_mean) / volume_std

        return df

    def calculate_volatility_factors(self, df):
        """计算波动率因子"""
        df = df.copy()

        # 已实现波动率
        for window in [5, 10, 20, 60]:
            df[f'realized_vol_{window}'] = df['returns'].rolling(window).std() * np.sqrt(1440)  # 年化
            df[f'vol_of_vol_{window}'] = df[f'realized_vol_{window}'].rolling(window).std()

        # Parkinson波动率
        df['parkinson_vol'] = np.sqrt(0.361 * (np.log(df['high']/df['low'])**2).rolling(window=20).mean())

        # Garman-Klass波动率
        df['gk_vol'] = np.sqrt(0.5 * (np.log(df['high']/df['low'])**2) -
                           (2*np.log(2)-1) * (np.log(df['close']/df['open'])**2)).rolling(window=20).mean()

        # 波动率比率
        for window in [10, 20]:
            short_vol = df['returns'].rolling(window).std()
            long_vol = df['returns'].rolling(window*2).std()
            df[f'vol_ratio_{window}'] = short_vol / long_vol

        return df

    def calculate_all_factors(self, data_dict):
        """计算所有50个因子"""
        print("🧮 计算50个经典量价因子...")
        print("=" * 60)

        factor_definitions = {
            # 动量因子类 (15个)
            'MOM_1D': lambda df: df['close'] / df['close'].shift(1) - 1,
            'MOM_3D': lambda df: df['close'] / df['close'].shift(3) - 1,
            'MOM_5D': lambda df: df['close'] / df['close'].shift(5) - 1,
            'MOM_10D': lambda df: df['close'] / df['close'].shift(10) - 1,
            'MOM_20D': lambda df: df['close'] / df['close'].shift(20) - 1,
            'MOM_60D': lambda df: df['close'] / df['close'].shift(60) - 1,
            'MOM_MA_5D': lambda df: df['returns'].rolling(5).mean(),
            'MOM_MA_10D': lambda df: df['returns'].rolling(10).mean(),
            'MOM_MA_20D': lambda df: df['returns'].rolling(20).mean(),
            'VWAP_MOM_5D': lambda df: (df['close'] / ((df['close'] * df['volume']).rolling(5).sum() / df['volume'].rolling(5).sum()) - 1),
            'VWAP_MOM_10D': lambda df: (df['close'] / ((df['close'] * df['volume']).rolling(10).sum() / df['volume'].rolling(10).sum()) - 1),
            'VWAP_MOM_20D': lambda df: (df['close'] / ((df['close'] * df['volume']).rolling(20).sum() / df['volume'].rolling(20).sum()) - 1),
            'PRICE_ACCEL_5D': lambda df: df['returns'].rolling(5).mean() - df['returns'].rolling(10).mean(),
            'PRICE_ACCEL_10D': lambda df: df['returns'].rolling(10).mean() - df['returns'].rolling(20).mean(),
            'VOLUME_PRICE_TREND': lambda df: (df['volume'] * df['returns']).rolling(5).mean(),

            # 反转因子类 (10个)
            'REV_1D': lambda df: -df['returns'].shift(1),
            'REV_2D': lambda df: -df['returns'].shift(2),
            'REV_3D': lambda df: -df['returns'].shift(3),
            'REV_5D': lambda df: -df['returns'].shift(5),
            'REV_10D': lambda df: -(df['close'] / df['close'].shift(10) - 1),
            'REV_20D': lambda df: -(df['close'] / df['close'].shift(20) - 1),
            'RSI_REV': lambda df: (50 - df['rsi']) / 50,
            'BB_REV': lambda df: (df['bb_middle'] - df['close']) / (df['bb_upper'] - df['bb_lower']),
            'SHORT_REV_MA': lambda df: -df['returns'].rolling(3).mean(),
            'LONG_REV_MA': lambda df: -(df['close'] / df['close'].shift(20) - 1),

            # 成交量因子类 (12个)
            'VOL_MOM_1D': lambda df: df['volume'] / df['volume'].shift(1) - 1,
            'VOL_MOM_5D': lambda df: df['volume'] / df['volume'].shift(5) - 1,
            'VOL_MOM_10D': lambda df: df['volume'] / df['volume'].shift(10) - 1,
            'VOL_RATIO_5D': lambda df: df['volume'] / df['volume'].rolling(5).mean(),
            'VOL_RATIO_10D': lambda df: df['volume'] / df['volume'].rolling(10).mean(),
            'VOL_RATIO_20D': lambda df: df['volume'] / df['volume'].rolling(20).mean(),
            'VOL_ZSCORE_20D': lambda df: (df['volume'] - df['volume'].rolling(20).mean()) / df['volume'].rolling(20).std(),
            'PRICE_VOL_CORR_5D': lambda df: df['returns'].rolling(5).corr(df['volume'].pct_change()),
            'PRICE_VOL_CORR_10D': lambda df: df['returns'].rolling(10).corr(df['volume'].pct_change()),
            'VOL_CHANGE_STD_5D': lambda df: df['volume'].pct_change().rolling(5).std(),
            'VOL_CHANGE_STD_10D': lambda df: df['volume'].pct_change().rolling(10).std(),
            'VWAP_RATIO_5D': lambda df: df['close'] / ((df['close'] * df['volume']).rolling(5).sum() / df['volume'].rolling(5).sum()),

            # 技术指标因子类 (8个)
            'RSI': lambda df: df['rsi'],
            'MACD': lambda df: df['macd'],
            'MACD_SIGNAL': lambda df: df['macd_signal'],
            'MACD_HIST': lambda df: df['macd_histogram'],
            'BB_POSITION': lambda df: (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower']),
            'MA_RATIO_5D': lambda df: df['close'] / df['close'].rolling(5).mean(),
            'MA_RATIO_10D': lambda df: df['close'] / df['close'].rolling(10).mean(),
            'MA_RATIO_20D': lambda df: df['close'] / df['close'].rolling(20).mean(),

            # 波动率因子类 (5个)
            'REALIZED_VOL_5D': lambda df: df['returns'].rolling(5).std() * np.sqrt(1440),
            'REALIZED_VOL_10D': lambda df: df['returns'].rolling(10).std() * np.sqrt(1440),
            'REALIZED_VOL_20D': lambda df: df['returns'].rolling(20).std() * np.sqrt(1440),
            'VOL_RATIO_5D': lambda df: df['returns'].rolling(5).std() / df['returns'].rolling(10).std(),
            'VOL_RATIO_10D': lambda df: df['returns'].rolling(10).std() / df['returns'].rolling(20).std(),
        }

        for symbol, data in data_dict.items():
            print(f"📊 计算 {symbol} 的50个因子...")

            # 计算基础指标
            data_with_indicators = self.calculate_basic_indicators(data)
            data_with_momentum = self.calculate_momentum_factors(data_with_indicators)
            data_with_reversal = self.calculate_reversal_factors(data_with_momentum)
            data_with_volume = self.calculate_volume_factors(data_with_reversal)
            data_with_volatility = self.calculate_volatility_factors(data_with_volume)

            # 计算所有因子
            factor_df = pd.DataFrame(index=data_with_volatility.index)

            for factor_name, factor_func in factor_definitions.items():
                try:
                    factor_df[factor_name] = factor_func(data_with_volatility)
                except Exception as e:
                    print(f"   ⚠️ 因子 {factor_name} 计算失败: {e}")
                    factor_df[factor_name] = np.nan

            # 添加未来收益率（用于IC计算）
            factor_df['future_returns_1d'] = data_with_volatility['close'].shift(-1) / data_with_volatility['close'] - 1
            factor_df['future_returns_5d'] = data_with_volatility['close'].shift(-5) / data_with_volatility['close'] - 1
            factor_df['future_returns_10d'] = data_with_volatility['close'].shift(-10) / data_with_volatility['close'] - 1

            print(f"✅ {symbol} 因子计算完成: {len(factor_df.columns)} 个因子")

            self.factors[symbol] = factor_df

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

                # 计算1日IC
                future_returns = factor_df['future_returns_1d']
                valid_data = factor_values.notna() & future_returns.notna()

                if valid_data.sum() > 100:  # 至少需要100个有效数据点
                    ic = factor_values[valid_data].corr(future_returns[valid_data])
                    ic_values[factor] = ic

                    # 计算IR（IC的均值除以标准差）
                    ic_series = []
                    window = 1440  # 1天的数据量

                    for i in range(window, len(factor_df)):
                        factor_window = factor_values.iloc[i-window:i]
                        return_window = future_returns.iloc[i-window:i]
                        valid_window = factor_window.notna() & return_window.notna()

                        if valid_window.sum() > 50:
                            window_ic = factor_window[valid_window].corr(return_window[valid_window])
                            ic_series.append(window_ic)

                    if ic_series:
                        ir = np.mean(ic_series) / np.std(ic_series) if np.std(ic_series) > 0 else 0
                        ir_values[factor] = ir

            self.ic_values[symbol] = ic_values
            self.ir_values[symbol] = ir_values

            # 打印Top 10 IC因子
            ic_sorted = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)
            print(f"📊 {symbol} Top 10 IC因子:")
            for i, (factor, ic) in enumerate(ic_sorted[:10]):
                ir = ir_values.get(factor, 0)
                print(f"   {i+1:2d}. {factor:20s}: IC={ic:+.4f}, IR={ir:+.4f}")

            print()

    def calculate_correlations(self):
        """计算因子相关性矩阵"""
        print("🔗 计算因子相关性...")
        print("=" * 60)

        for symbol in self.factors:
            factor_df = self.factors[symbol]

            # 获取因子列
            factor_columns = [col for col in factor_df.columns if not col.startswith('future_returns')]

            # 计算相关性矩阵
            factor_data = factor_df[factor_columns]
            correlation_matrix = factor_data.corr()

            # 只保留上三角矩阵
            mask = np.triu(np.ones_like(correlation_matrix, dtype=bool))
            upper_triangle = correlation_matrix.where(mask)

            self.factor_correlations[symbol] = {
                'full_matrix': correlation_matrix,
                'upper_triangle': upper_triangle
            }

            # 找出高相关性因子对
            high_corr_pairs = []
            for i in range(len(factor_columns)):
                for j in range(i+1, len(factor_columns)):
                    corr_value = upper_triangle.iloc[i, j]
                    if not np.isnan(corr_value) and abs(corr_value) > 0.7:
                        high_corr_pairs.append((factor_columns[i], factor_columns[j], corr_value))

            high_corr_pairs.sort(key=lambda x: abs(x[2]), reverse=True)

            print(f"📊 {symbol} 高相关性因子对 (|corr| > 0.7):")
            for i, (factor1, factor2, corr) in enumerate(high_corr_pairs[:10]):
                print(f"   {i+1:2d}. {factor1:20s} <-> {factor2:20s}: {corr:+.4f}")

            print()

    def create_visualizations(self):
        """创建可视化图表"""
        print("📊 创建图形化展示...")
        print("=" * 60)

        # 创建输出目录
        os.makedirs('factor_analysis_results', exist_ok=True)

        for symbol in self.factors:
            print(f"📈 生成 {symbol} 的可视化图表...")

            # 1. IC值排序图
            self.plot_ic_ranking(symbol)

            # 2. 因子相关性热力图
            self.plot_correlation_heatmap(symbol)

            # 3. IC分布图
            self.plot_ic_distribution(symbol)

            # 4. 因子重要性分析
            self.plot_factor_importance(symbol)

        # 5. BTC vs ETH对比分析
        self.plot_btc_eth_comparison()

        print("✅ 所有图表已保存到 factor_analysis_results/ 目录")
        print()

    def plot_ic_ranking(self, symbol):
        """绘制IC值排序图"""
        ic_values = self.ic_values[symbol]
        ir_values = self.ir_values[symbol]

        # 按IC绝对值排序
        sorted_factors = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)
        factors, ics = zip(*sorted_factors)
        irs = [ir_values.get(factor, 0) for factor in factors]

        # 创建图表
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 12))

        # IC值柱状图
        colors = ['red' if ic < 0 else 'green' for ic in ics]
        bars = ax1.bar(range(len(factors)), ics, color=colors, alpha=0.7)
        ax1.set_title(f'{symbol} 因子IC值排序 (按绝对值)', fontsize=16, fontweight='bold')
        ax1.set_xlabel('因子排名', fontsize=12)
        ax1.set_ylabel('IC值', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        # 添加因子标签
        ax1.set_xticks(range(0, len(factors), 5))
        ax1.set_xticklabels([factors[i] for i in range(0, len(factors), 5)], rotation=45, ha='right')

        # IR值柱状图
        bars2 = ax2.bar(range(len(factors)), irs, color='steelblue', alpha=0.7)
        ax2.set_title(f'{symbol} 因子IR值排序', fontsize=16, fontweight='bold')
        ax2.set_xlabel('因子排名', fontsize=12)
        ax2.set_ylabel('IR值', fontsize=12)
        ax2.grid(True, alpha=0.3)
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        ax2.set_xticks(range(0, len(factors), 5))
        ax2.set_xticklabels([factors[i] for i in range(0, len(factors), 5)], rotation=45, ha='right')

        plt.tight_layout()
        plt.savefig(f'factor_analysis_results/{symbol}_ic_ranking.png', dpi=300, bbox_inches='tight')
        plt.close()

    def plot_correlation_heatmap(self, symbol):
        """绘制因子相关性热力图"""
        correlation_matrix = self.factor_correlations[symbol]['full_matrix']

        # 只显示前20个因子的相关性（避免图表过于复杂）
        factors_to_show = correlation_matrix.columns[:20]
        corr_subset = correlation_matrix.loc[factors_to_show, factors_to_show]

        plt.figure(figsize=(16, 12))

        # 创建热力图
        mask = np.triu(np.ones_like(corr_subset, dtype=bool))
        sns.heatmap(corr_subset, mask=mask, annot=True, cmap='RdBu_r', center=0,
                   square=True, linewidths=0.5, cbar_kws={"shrink": .8},
                   fmt='.2f', annot_kws={"size": 8})

        plt.title(f'{symbol} 前20个因子相关性热力图', fontsize=16, fontweight='bold')
        plt.xticks(rotation=45, ha='right')
        plt.yticks(rotation=0)
        plt.tight_layout()
        plt.savefig(f'factor_analysis_results/{symbol}_correlation_heatmap.png', dpi=300, bbox_inches='tight')
        plt.close()

    def plot_ic_distribution(self, symbol):
        """绘制IC值分布图"""
        ic_values = self.ic_values[symbol]

        ics = list(ic_values.values())

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

        # IC值分布直方图
        ax1.hist(ics, bins=20, alpha=0.7, color='skyblue', edgecolor='black')
        ax1.set_title(f'{symbol} IC值分布', fontsize=14, fontweight='bold')
        ax1.set_xlabel('IC值', fontsize=12)
        ax1.set_ylabel('频数', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.axvline(x=0, color='red', linestyle='--', linewidth=2)

        # 添加统计信息
        mean_ic = np.mean(ics)
        std_ic = np.std(ics)
        ax1.axvline(x=mean_ic, color='green', linestyle='--', linewidth=2, label=f'均值: {mean_ic:.4f}')
        ax1.legend()

        # IC绝对值分布
        abs_ics = [abs(ic) for ic in ics]
        ax2.hist(abs_ics, bins=20, alpha=0.7, color='lightcoral', edgecolor='black')
        ax2.set_title(f'{symbol} |IC|值分布', fontsize=14, fontweight='bold')
        ax2.set_xlabel('|IC|值', fontsize=12)
        ax2.set_ylabel('频数', fontsize=12)
        ax2.grid(True, alpha=0.3)

        # 添加统计信息
        mean_abs_ic = np.mean(abs_ics)
        ax2.axvline(x=mean_abs_ic, color='blue', linestyle='--', linewidth=2, label=f'均值: {mean_abs_ic:.4f}')
        ax2.legend()

        plt.tight_layout()
        plt.savefig(f'factor_analysis_results/{symbol}_ic_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()

    def plot_factor_importance(self, symbol):
        """绘制因子重要性分析图"""
        ic_values = self.ic_values[symbol]
        ir_values = self.ir_values[symbol]

        # 按IC绝对值排序，取前15个
        sorted_factors = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)[:15]
        factors, ics = zip(*sorted_factors)
        irs = [ir_values.get(factor, 0) for factor in factors]

        fig, ax = plt.subplots(figsize=(12, 8))

        # 创建散点图
        colors = ['red' if ic < 0 else 'green' for ic in ics]
        scatter = ax.scatter(irs, ics, c=colors, s=100, alpha=0.7, edgecolors='black')

        # 添加因子标签
        for i, factor in enumerate(factors):
            ax.annotate(factor, (irs[i], ics[i]), xytext=(5, 5), textcoords='offset points',
                       fontsize=9, ha='left', va='bottom')

        ax.set_title(f'{symbol} 因子重要性分析 (IC vs IR)', fontsize=16, fontweight='bold')
        ax.set_xlabel('IR值', fontsize=12)
        ax.set_ylabel('IC值', fontsize=12)
        ax.grid(True, alpha=0.3)
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax.axvline(x=0, color='black', linestyle='-', linewidth=0.5)

        # 添加图例
        from matplotlib.lines import Line2D
        legend_elements = [Line2D([0], [0], marker='o', color='w', markerfacecolor='green', markersize=10, label='正IC'),
                          Line2D([0], [0], marker='o', color='w', markerfacecolor='red', markersize=10, label='负IC')]
        ax.legend(handles=legend_elements)

        plt.tight_layout()
        plt.savefig(f'factor_analysis_results/{symbol}_factor_importance.png', dpi=300, bbox_inches='tight')
        plt.close()

    def plot_btc_eth_comparison(self):
        """绘制BTC vs ETH对比分析"""
        btc_ic = self.ic_values.get('BTC', {})
        eth_ic = self.ic_values.get('ETH', {})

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
                'eth_ic': eth_ic[factor]
            })

        comparison_df = pd.DataFrame(comparison_data)
        comparison_df['ic_diff'] = comparison_df['btc_ic'] - comparison_df['eth_ic']

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))

        # BTC vs ETH IC散点图
        ax1.scatter(comparison_df['btc_ic'], comparison_df['eth_ic'], alpha=0.6, s=50)

        # 添加对角线
        min_ic = min(comparison_df['btc_ic'].min(), comparison_df['eth_ic'].min())
        max_ic = max(comparison_df['btc_ic'].max(), comparison_df['eth_ic'].max())
        ax1.plot([min_ic, max_ic], [min_ic, max_ic], 'r--', alpha=0.8)

        ax1.set_title('BTC vs ETH IC值对比', fontsize=14, fontweight='bold')
        ax1.set_xlabel('BTC IC值', fontsize=12)
        ax1.set_ylabel('ETH IC值', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax1.axvline(x=0, color='black', linestyle='-', linewidth=0.5)

        # IC差异分布
        ax2.hist(comparison_df['ic_diff'], bins=20, alpha=0.7, color='purple', edgecolor='black')
        ax2.set_title('BTC-ETH IC差异分布', fontsize=14, fontweight='bold')
        ax2.set_xlabel('IC差异 (BTC - ETH)', fontsize=12)
        ax2.set_ylabel('频数', fontsize=12)
        ax2.grid(True, alpha=0.3)
        ax2.axvline(x=0, color='red', linestyle='--', linewidth=2)

        plt.tight_layout()
        plt.savefig(f'factor_analysis_results/btc_eth_comparison.png', dpi=300, bbox_inches='tight')
        plt.close()

    def generate_report(self):
        """生成数据分析报告"""
        print("📝 生成数据分析报告...")
        print("=" * 60)

        report = []
        report.append("# 量化因子分析报告")
        report.append("=" * 50)
        report.append("")

        # 报告概述
        report.append("## 📊 分析概述")
        report.append("")
        report.append(f"- **分析时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"- **数据标的**: BTC, ETH")
        report.append(f"- **数据周期**: 3个月 (91天)")
        report.append(f"- **数据频率**: 1分钟K线")
        report.append(f"- **因子数量**: 50个经典量价因子")
        report.append(f"- **训练/预测比例**: 2:1")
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

        # 因子表现分析
        report.append("## 🎯 因子表现分析")
        report.append("")

        for symbol in self.factors:
            ic_values = self.ic_values[symbol]
            ir_values = self.ir_values[symbol]

            report.append(f"### {symbol} 因子表现")
            report.append("")

            # IC统计
            ics = list(ic_values.values())
            abs_ics = [abs(ic) for ic in ics]

            report.append(f"**IC统计**:")
            report.append(f"- 平均IC: {np.mean(ics):.4f}")
            report.append(f"- IC标准差: {np.std(ics):.4f}")
            report.append(f"- 平均|IC|: {np.mean(abs_ics):.4f}")
            report.append(f"- 最大IC: {np.max(ics):.4f}")
            report.append(f"- 最小IC: {np.min(ics):.4f}")
            report.append("")

            # IR统计
            irs = list(ir_values.values())
            report.append(f"**IR统计**:")
            report.append(f"- 平均IR: {np.mean(irs):.4f}")
            report.append(f"- IR标准差: {np.std(irs):.4f}")
            report.append(f"- 最大IR: {np.max(irs):.4f}")
            report.append(f"- 最小IR: {np.min(irs):.4f}")
            report.append("")

            # Top 10 因子
            sorted_factors = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)[:10]
            report.append("**Top 10 因子 (按|IC|排序)**:")
            report.append("")
            report.append("| 排名 | 因子名称 | IC值 | IR值 |")
            report.append("|------|----------|------|------|")

            for i, (factor, ic) in enumerate(sorted_factors, 1):
                ir = ir_values.get(factor, 0)
                report.append(f"| {i:2d} | {factor:20s} | {ic:+.4f} | {ir:+.4f} |")

            report.append("")

        # 因子相关性分析
        report.append("## 🔗 因子相关性分析")
        report.append("")

        for symbol in self.factor_correlations:
            correlation_matrix = self.factor_correlations[symbol]['full_matrix']

            # 找出高相关性因子对
            high_corr_pairs = []
            factors = correlation_matrix.columns

            for i in range(len(factors)):
                for j in range(i+1, len(factors)):
                    corr_value = correlation_matrix.iloc[i, j]
                    if not np.isnan(corr_value) and abs(corr_value) > 0.7:
                        high_corr_pairs.append((factors[i], factors[j], corr_value))

            high_corr_pairs.sort(key=lambda x: abs(x[2]), reverse=True)

            report.append(f"### {symbol} 高相关性因子对")
            report.append("")
            report.append("**|corr| > 0.7 的因子对**:")
            report.append("")

            if high_corr_pairs:
                report.append("| 因子1 | 因子2 | 相关系数 |")
                report.append("|-------|-------|----------|")

                for factor1, factor2, corr in high_corr_pairs[:10]:
                    report.append(f"| {factor1:20s} | {factor2:20s} | {corr:+.4f} |")
            else:
                report.append("未发现高相关性因子对")

            report.append("")

        # BTC vs ETH对比
        report.append("## ⚖️ BTC vs ETH 对比分析")
        report.append("")

        if 'BTC' in self.ic_values and 'ETH' in self.ic_values:
            btc_ic = self.ic_values['BTC']
            eth_ic = self.ic_values['ETH']

            common_factors = set(btc_ic.keys()) & set(eth_ic.keys())

            if common_factors:
                # 计算相关性
                btc_ics = [btc_ic[factor] for factor in common_factors]
                eth_ics = [eth_ic[factor] for factor in common_factors]

                correlation = np.corrcoef(btc_ics, eth_ics)[0, 1]

                report.append(f"**IC相关性**: {correlation:.4f}")
                report.append("")

                # 找出差异最大的因子
                diff_data = []
                for factor in common_factors:
                    diff = abs(btc_ic[factor] - eth_ic[factor])
                    diff_data.append((factor, diff, btc_ic[factor], eth_ic[factor]))

                diff_data.sort(key=lambda x: x[1], reverse=True)

                report.append("**IC差异最大的因子**:")
                report.append("")
                report.append("| 因子名称 | BTC IC | ETH IC | 差异 |")
                report.append("|----------|--------|--------|------|")

                for factor, diff, btc_ic_val, eth_ic_val in diff_data[:10]:
                    report.append(f"| {factor:20s} | {btc_ic_val:+.4f} | {eth_ic_val:+.4f} | {diff:+.4f} |")

                report.append("")

        # 投资建议
        report.append("## 💡 投资建议")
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

        # 计算平均IC
        avg_ic = {}
        for factor, ic_list in all_factors.items():
            avg_ic[factor] = np.mean([abs(ic) for ic in ic_list])

        best_factors = sorted(avg_ic.items(), key=lambda x: x[1], reverse=True)[:10]

        report.append("**推荐关注的前10个因子**:")
        report.append("")
        report.append("| 排名 | 因子名称 | 平均|IC| |")
        report.append("|------|----------|---------|")

        for i, (factor, avg_ic_val) in enumerate(best_factors, 1):
            report.append(f"| {i:2d} | {factor:20s} | {avg_ic_val:.4f} |")

        report.append("")
        report.append("### 风险提示")
        report.append("")
        report.append("- 历史表现不代表未来收益")
        report.append("- 因子有效性可能随市场环境变化")
        report.append("- 建议结合多个因子使用")
        report.append("- 注意因子拥挤度风险")
        report.append("")

        # 保存报告
        report_text = '\n'.join(report)

        with open('factor_analysis_results/quant_factor_analysis_report.md', 'w', encoding='utf-8') as f:
            f.write(report_text)

        print("✅ 报告已保存到 factor_analysis_results/quant_factor_analysis_report.md")
        print()

    def create_factor_definitions(self):
        """创建50个量价因子构造说明"""
        print("📚 整理50个量价因子构造说明...")
        print("=" * 60)

        definitions = {
            # 动量因子类
            'MOM_1D': '1日动量因子 = (当日收盘价 / 前一日收盘价) - 1',
            'MOM_3D': '3日动量因子 = (当日收盘价 / 3日前收盘价) - 1',
            'MOM_5D': '5日动量因子 = (当日收盘价 / 5日前收盘价) - 1',
            'MOM_10D': '10日动量因子 = (当日收盘价 / 10日前收盘价) - 1',
            'MOM_20D': '20日动量因子 = (当日收盘价 / 20日前收盘价) - 1',
            'MOM_60D': '60日动量因子 = (当日收盘价 / 60日前收盘价) - 1',
            'MOM_MA_5D': '5日收益率均值 = 过去5日收益率的算术平均',
            'MOM_MA_10D': '10日收益率均值 = 过去10日收益率的算术平均',
            'MOM_MA_20D': '20日收益率均值 = 过去20日收益率的算术平均',
            'VWAP_MOM_5D': '5日成交量加权价格动量 = (当日收盘价 / 过去5日VWAP) - 1',
            'VWAP_MOM_10D': '10日成交量加权价格动量 = (当日收盘价 / 过去10日VWAP) - 1',
            'VWAP_MOM_20D': '20日成交量加权价格动量 = (当日收盘价 / 过去20日VWAP) - 1',
            'PRICE_ACCEL_5D': '5日价格加速度 = 5日收益率均值 - 10日收益率均值',
            'PRICE_ACCEL_10D': '10日价格加速度 = 10日收益率均值 - 20日收益率均值',
            'VOLUME_PRICE_TREND': '成交量价格趋势 = 过去5日成交量*收益率的均值',

            # 反转因子类
            'REV_1D': '1日反转因子 = -前1日收益率',
            'REV_2D': '2日反转因子 = -前2日收益率',
            'REV_3D': '3日反转因子 = -前3日收益率',
            'REV_5D': '5日反转因子 = -前5日收益率',
            'REV_10D': '10日反转因子 = -(当日收盘价 / 10日前收盘价 - 1)',
            'REV_20D': '20日反转因子 = -(当日收盘价 / 20日前收盘价 - 1)',
            'RSI_REV': 'RSI反转因子 = (50 - RSI) / 50',
            'BB_REV': '布林带反转因子 = (布林带中轨 - 当日收盘价) / (布林带上轨 - 布林带下轨)',
            'SHORT_REV_MA': '短期反转均值 = -过去3日收益率的均值',
            'LONG_REV_MA': '长期反转均值 = -(当日收盘价 / 20日前收盘价 - 1)',

            # 成交量因子类
            'VOL_MOM_1D': '1日成交量动量 = (当日成交量 / 前一日成交量) - 1',
            'VOL_MOM_5D': '5日成交量动量 = (当日成交量 / 5日前成交量) - 1',
            'VOL_MOM_10D': '10日成交量动量 = (当日成交量 / 10日前成交量) - 1',
            'VOL_RATIO_5D': '5日成交量比率 = 当日成交量 / 过去5日成交量均值',
            'VOL_RATIO_10D': '10日成交量比率 = 当日成交量 / 过去10日成交量均值',
            'VOL_RATIO_20D': '20日成交量比率 = 当日成交量 / 过去20日成交量均值',
            'VOL_ZSCORE_20D': '20日成交量Z得分 = (当日成交量 - 过去20日成交量均值) / 过去20日成交量标准差',
            'PRICE_VOL_CORR_5D': '5日价量相关性 = 过去5日收益率与成交量变化率的相关系数',
            'PRICE_VOL_CORR_10D': '10日价量相关性 = 过去10日收益率与成交量变化率的相关系数',
            'VOL_CHANGE_STD_5D': '5日成交量变化标准差 = 过去5日成交量变化率的标准差',
            'VOL_CHANGE_STD_10D': '10日成交量变化标准差 = 过去10日成交量变化率的标准差',
            'VWAP_RATIO_5D': '5日VWAP比率 = 当日收盘价 / 过去5日成交量加权平均价格',

            # 技术指标因子类
            'RSI': '相对强弱指数 = 100 - (100 / (1 + RS))，其中RS = 过去14日上涨均值 / 下跌均值',
            'MACD': 'MACD指标 = 12日指数移动平均 - 26日指数移动平均',
            'MACD_SIGNAL': 'MACD信号线 = MACD的9日指数移动平均',
            'MACD_HIST': 'MACD柱状图 = MACD - MACD信号线',
            'BB_POSITION': '布林带位置 = (当日收盘价 - 布林带下轨) / (布林带上轨 - 布林带下轨)',
            'MA_RATIO_5D': '5日均线比率 = 当日收盘价 / 过去5日收盘价均值',
            'MA_RATIO_10D': '10日均线比率 = 当日收盘价 / 过去10日收盘价均值',
            'MA_RATIO_20D': '20日均线比率 = 当日收盘价 / 过去20日收盘价均值',

            # 波动率因子类
            'REALIZED_VOL_5D': '5日已实现波动率 = 过去5日收益率标准差 * sqrt(1440)',
            'REALIZED_VOL_10D': '10日已实现波动率 = 过去10日收益率标准差 * sqrt(1440)',
            'REALIZED_VOL_20D': '20日已实现波动率 = 过去20日收益率标准差 * sqrt(1440)',
            'VOL_RATIO_5D': '5日波动率比率 = 5日波动率 / 10日波动率',
            'VOL_RATIO_10D': '10日波动率比率 = 10日波动率 / 20日波动率',
        }

        # 按IC绝对值排序（如果有数据的话）
        if self.ic_values:
            # 计算所有标的的平均IC
            avg_ic = {}
            for symbol in self.ic_values:
                for factor, ic in self.ic_values[symbol].items():
                    if factor not in avg_ic:
                        avg_ic[factor] = []
                    avg_ic[factor].append(abs(ic))

            # 计算平均绝对IC
            final_avg_ic = {}
            for factor, ic_list in avg_ic.items():
                final_avg_ic[factor] = np.mean(ic_list)

            # 按平均绝对IC排序
            sorted_factors = sorted(final_avg_ic.items(), key=lambda x: x[1], reverse=True)

            definitions_text = []
            definitions_text.append("# 50个经典量价因子构造说明")
            definitions_text.append("=" * 50)
            definitions_text.append("")
            definitions_text.append("## 📊 因子按IC绝对值排序")
            definitions_text.append("")
            definitions_text.append("| 排名 | 因子代码 | 因子名称 | 构造公式 | 平均|IC| |")
            definitions_text.append("|------|----------|----------|----------|----------|")

            for i, (factor, avg_ic_val) in enumerate(sorted_factors, 1):
                if factor in definitions:
                    definitions_text.append(f"| {i:2d} | {factor:20s} | {factor} | {definitions[factor]:60s} | {avg_ic_val:.4f} |")

            definitions_text.append("")
            definitions_text.append("")
            definitions_text.append("## 📋 因子分类说明")
            definitions_text.append("")

            # 按类别分组
            categories = {
                '动量因子类': [f for f in sorted_factors if f[0].startswith('MOM') or 'VWAP' in f[0] or 'ACCEL' in f[0] or 'VOLUME_PRICE' in f[0]],
                '反转因子类': [f for f in sorted_factors if f[0].startswith('REV') or 'RSI_REV' in f[0] or 'BB_REV' in f[0]],
                '成交量因子类': [f for f in sorted_factors if f[0].startswith('VOL') or 'PRICE_VOL' in f[0]],
                '技术指标因子类': [f for f in sorted_factors if f[0] in ['RSI', 'MACD', 'MACD_SIGNAL', 'MACD_HIST', 'BB_POSITION'] or f[0].startswith('MA_RATIO')],
                '波动率因子类': [f for f in sorted_factors if 'VOL' in f[0] and 'REALIZED' in f[0] or f[0].startswith('VOL_RATIO')]
            }

            for category, factors in categories.items():
                definitions_text.append(f"### {category}")
                definitions_text.append("")
                definitions_text.append("| 因子代码 | 构造公式 | 平均|IC| |")
                definitions_text.append("|----------|----------|----------|")

                for factor, avg_ic_val in factors:
                    if factor in definitions:
                        definitions_text.append(f"| {factor:20s} | {definitions[factor]:60s} | {avg_ic_val:.4f} |")

                definitions_text.append("")

        else:
            # 如果没有IC数据，直接输出所有定义
            definitions_text = []
            definitions_text.append("# 50个经典量价因子构造说明")
            definitions_text.append("=" * 50)
            definitions_text.append("")

            categories = {
                '动量因子类': [f for f in definitions.keys() if f.startswith('MOM') or 'VWAP' in f or 'ACCEL' in f or 'VOLUME_PRICE' in f],
                '反转因子类': [f for f in definitions.keys() if f.startswith('REV') or 'RSI_REV' in f or 'BB_REV' in f],
                '成交量因子类': [f for f in definitions.keys() if f.startswith('VOL') or 'PRICE_VOL' in f],
                '技术指标因子类': [f for f in definitions.keys() if f in ['RSI', 'MACD', 'MACD_SIGNAL', 'MACD_HIST', 'BB_POSITION'] or f.startswith('MA_RATIO')],
                '波动率因子类': [f for f in definitions.keys() if 'REALIZED' in f or f.startswith('VOL_RATIO')]
            }

            for category, factors in categories.items():
                definitions_text.append(f"## {category}")
                definitions_text.append("")
                definitions_text.append("| 因子代码 | 构造公式 |")
                definitions_text.append("|----------|----------|")

                for factor in factors:
                    definitions_text.append(f"| {factor:20s} | {definitions[factor]:60s} |")

                definitions_text.append("")

        # 保存因子定义
        definitions_content = '\n'.join(definitions_text)

        with open('factor_analysis_results/factor_definitions.md', 'w', encoding='utf-8') as f:
            f.write(definitions_content)

        print("✅ 因子定义已保存到 factor_analysis_results/factor_definitions.md")
        print()

    def run_complete_analysis(self):
        """运行完整的因子分析"""
        print("🚀 开始完整的量化因子分析")
        print("=" * 60)

        # 1. 加载数据
        self.load_data()

        # 2. 分割数据
        self.split_data()

        # 3. 计算因子
        self.calculate_all_factors(self.train_data)

        # 4. 计算IC/IR
        self.calculate_ic_ir()

        # 5. 计算相关性
        self.calculate_correlations()

        # 6. 创建可视化
        self.create_visualizations()

        # 7. 生成报告
        self.generate_report()

        # 8. 创建因子定义
        self.create_factor_definitions()

        print("🎉 完整的量化因子分析已完成！")
        print("📁 所有结果已保存到 factor_analysis_results/ 目录")
        print("\n📊 生成的文件:")
        print("  - quant_factor_analysis_report.md  # 详细分析报告")
        print("  - factor_definitions.md             # 50个因子构造说明")
        print("  - *_ic_ranking.png                  # IC值排序图")
        print("  - *_correlation_heatmap.png         # 相关性热力图")
        print("  - *_ic_distribution.png             # IC分布图")
        print("  - *_factor_importance.png           # 因子重要性图")
        print("  - btc_eth_comparison.png            # BTC vs ETH对比图")

# 主程序
if __name__ == "__main__":
    try:
        analyzer = QuantFactorAnalyzer()
        analyzer.run_complete_analysis()
    except Exception as e:
        print(f"❌ 分析过程中出现错误: {e}")
        import traceback
        traceback.print_exc()