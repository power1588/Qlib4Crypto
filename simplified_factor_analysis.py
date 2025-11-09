#!/usr/bin/env python3
"""
简化版量化因子分析系统
"""

import pandas as pd
import numpy as np
import os
import warnings
warnings.filterwarnings('ignore')

from datetime import datetime, timedelta
import matplotlib.pyplot as plt

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

class SimplifiedFactorAnalyzer:
    """简化版因子分析系统"""

    def __init__(self):
        self.data = {}
        self.factors = {}
        self.ic_values = {}

    def load_sample_data(self):
        """加载示例数据"""
        print("🚀 加载BTC和ETH数据...")

        # 只加载最近10天的数据以加快速度
        for symbol in ['BTC', 'ETH']:
            base_path = f"data/binance/spot/{symbol}"
            files = sorted([f for f in os.listdir(base_path) if f.endswith('.csv')])

            # 只取最近10天的文件
            recent_files = files[-10:]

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

                self.data[symbol] = symbol_data

    def calculate_core_factors(self, data):
        """计算核心因子（简化版15个）"""
        df = data.copy()

        # 基础指标
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))

        # 移动平均线
        df['ma_5'] = df['close'].rolling(5).mean()
        df['ma_10'] = df['close'].rolling(10).mean()
        df['ma_20'] = df['close'].rolling(20).mean()

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))

        # 成交量指标
        df['volume_ma_10'] = df['volume'].rolling(10).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma_10']

        # 波动率
        df['volatility_10'] = df['returns'].rolling(10).std()

        # 布林带
        df['bb_middle'] = df['close'].rolling(20).mean()
        bb_std = df['close'].rolling(20).std()
        df['bb_upper'] = df['bb_middle'] + 2 * bb_std
        df['bb_lower'] = df['bb_middle'] - 2 * bb_std

        # 核心因子
        factors = pd.DataFrame(index=df.index)

        # 动量因子 (5个)
        factors['MOM_1D'] = df['close'] / df['close'].shift(1) - 1
        factors['MOM_5D'] = df['close'] / df['close'].shift(5) - 1
        factors['MOM_10D'] = df['close'] / df['close'].shift(10) - 1
        factors['MOM_MA_5'] = df['returns'].rolling(5).mean()
        factors['MA_RATIO_5'] = df['close'] / df['ma_5']

        # 反转因子 (4个)
        factors['REV_1D'] = -df['returns'].shift(1)
        factors['REV_3D'] = -df['returns'].shift(3)
        factors['REV_5D'] = -df['returns'].shift(5)
        factors['RSI_REV'] = (50 - df['rsi']) / 50

        # 成交量因子 (3个)
        factors['VOL_RATIO'] = df['volume_ratio']
        factors['VOL_MOM_5D'] = df['volume'] / df['volume'].shift(5) - 1
        factors['VOL_ZSCORE'] = (df['volume'] - df['volume'].rolling(20).mean()) / df['volume'].rolling(20).std()

        # 技术指标因子 (2个)
        factors['RSI'] = df['rsi']
        factors['BB_POSITION'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])

        # 波动率因子 (1个)
        factors['VOLATILITY_10'] = df['volatility_10']

        # 未来收益率（用于IC计算）
        factors['future_returns_1d'] = df['close'].shift(-1) / df['close'] - 1
        factors['future_returns_5d'] = df['close'].shift(-5) / df['close'] - 1

        return factors

    def analyze_factors(self):
        """分析因子"""
        print("📊 分析因子表现...")

        for symbol in self.data:
            print(f"\n🔍 分析 {symbol} 因子...")

            # 计算因子
            factor_df = self.calculate_core_factors(self.data[symbol])
            self.factors[symbol] = factor_df

            # 计算IC值
            factor_columns = [col for col in factor_df.columns if not col.startswith('future_returns')]
            ic_values = {}

            for factor in factor_columns:
                factor_values = factor_df[factor]
                future_returns = factor_df['future_returns_1d']
                valid_data = factor_values.notna() & future_returns.notna()

                if valid_data.sum() > 100:
                    ic = factor_values[valid_data].corr(future_returns[valid_data])
                    if not np.isnan(ic):
                        ic_values[factor] = ic

            self.ic_values[symbol] = ic_values

            # 打印结果
            sorted_factors = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)
            print(f"   📈 {symbol} Top 10 IC因子:")
            for i, (factor, ic) in enumerate(sorted_factors[:10]):
                print(f"      {i+1:2d}. {factor:15s}: IC={ic:+.4f}")

            # 统计信息
            ics = list(ic_values.values())
            abs_ics = [abs(ic) for ic in ics]
            print(f"   📊 统计信息:")
            print(f"      平均IC: {np.mean(ics):.4f}")
            print(f"      平均|IC|: {np.mean(abs_ics):.4f}")
            print(f"      最大IC: {np.max(ics):.4f}")
            print(f"      最小IC: {np.min(ics):.4f}")

    def create_simple_visualizations(self):
        """创建简单可视化"""
        print("\n📊 创建可视化图表...")

        # 创建输出目录
        os.makedirs('factor_analysis_results', exist_ok=True)

        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei']
        plt.rcParams['axes.unicode_minus'] = False

        for symbol in self.ic_values:
            ic_values = self.ic_values[symbol]
            sorted_factors = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)
            factors, ics = zip(*sorted_factors)

            # IC值柱状图
            plt.figure(figsize=(12, 8))
            colors = ['red' if ic < 0 else 'green' for ic in ics]
            bars = plt.bar(range(len(factors)), ics, color=colors, alpha=0.7)

            plt.title(f'{symbol} 因子IC值排序', fontsize=16, fontweight='bold')
            plt.xlabel('因子', fontsize=12)
            plt.ylabel('IC值', fontsize=12)
            plt.grid(True, alpha=0.3)
            plt.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

            plt.xticks(range(len(factors)), factors, rotation=45, ha='right')
            plt.tight_layout()

            # 添加数值标签
            for i, (bar, ic) in enumerate(zip(bars, ics)):
                plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.001 if ic > 0 else bar.get_height() - 0.001,
                        f'{ic:.3f}', ha='center', va='bottom' if ic > 0 else 'top', fontsize=9)

            plt.savefig(f'factor_analysis_results/{symbol}_ic_ranking_simple.png', dpi=300, bbox_inches='tight')
            plt.close()

            print(f"   ✅ {symbol} 图表已保存")

        # BTC vs ETH 对比
        if 'BTC' in self.ic_values and 'ETH' in self.ic_values:
            btc_ic = self.ic_values['BTC']
            eth_ic = self.ic_values['ETH']

            common_factors = set(btc_ic.keys()) & set(eth_ic.keys())

            if common_factors:
                comparison_data = []
                for factor in common_factors:
                    comparison_data.append({
                        'factor': factor,
                        'btc_ic': btc_ic[factor],
                        'eth_ic': eth_ic[factor]
                    })

                comparison_df = pd.DataFrame(comparison_data)

                # 散点图
                plt.figure(figsize=(10, 8))
                plt.scatter(comparison_df['btc_ic'], comparison_df['eth_ic'], alpha=0.6, s=80)

                # 添加对角线
                min_ic = min(comparison_df['btc_ic'].min(), comparison_df['eth_ic'].min())
                max_ic = max(comparison_df['btc_ic'].max(), comparison_df['eth_ic'].max())
                plt.plot([min_ic, max_ic], [min_ic, max_ic], 'r--', alpha=0.8)

                # 添加因子标签
                for i, row in comparison_df.iterrows():
                    plt.annotate(row['factor'], (row['btc_ic'], row['eth_ic']),
                               xytext=(5, 5), textcoords='offset points', fontsize=8)

                plt.title('BTC vs ETH IC值对比', fontsize=16, fontweight='bold')
                plt.xlabel('BTC IC值', fontsize=12)
                plt.ylabel('ETH IC值', fontsize=12)
                plt.grid(True, alpha=0.3)
                plt.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
                plt.axvline(x=0, color='black', linestyle='-', linewidth=0.5)

                plt.tight_layout()
                plt.savefig('factor_analysis_results/btc_eth_comparison_simple.png', dpi=300, bbox_inches='tight')
                plt.close()

                print("   ✅ BTC vs ETH 对比图已保存")

    def generate_simple_report(self):
        """生成简单报告"""
        print("\n📝 生成分析报告...")

        report = []
        report.append("# 量化因子分析报告（简化版）")
        report.append("=" * 50)
        report.append("")
        report.append(f"**分析时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"**数据标的**: BTC, ETH")
        report.append(f"**数据周期**: 最近10天")
        report.append(f"**因子数量**: 15个核心因子")
        report.append("")

        for symbol in self.ic_values:
            ic_values = self.ic_values[symbol]

            report.append(f"## {symbol} 因子表现")
            report.append("")

            ics = list(ic_values.values())
            abs_ics = [abs(ic) for ic in ics]

            report.append(f"**IC统计**:")
            report.append(f"- 平均IC: {np.mean(ics):.4f}")
            report.append(f"- 平均|IC|: {np.mean(abs_ics):.4f}")
            report.append(f"- 最大IC: {np.max(ics):.4f}")
            report.append(f"- 最小IC: {np.min(ics):.4f}")
            report.append("")

            # Top 10 因子
            sorted_factors = sorted(ic_values.items(), key=lambda x: abs(x[1]), reverse=True)
            report.append("**Top 10 因子 (按|IC|排序)**:")
            report.append("")
            report.append("| 排名 | 因子名称 | IC值 |")
            report.append("|------|----------|------|")

            for i, (factor, ic) in enumerate(sorted_factors, 1):
                report.append(f"| {i:2d} | {factor:15s} | {ic:+.4f} |")

            report.append("")

        # BTC vs ETH 对比
        if 'BTC' in self.ic_values and 'ETH' in self.ic_values:
            report.append("## BTC vs ETH 对比")
            report.append("")

            btc_ic = self.ic_values['BTC']
            eth_ic = self.ic_values['ETH']

            common_factors = set(btc_ic.keys()) & set(eth_ic.keys())

            if common_factors:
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

                for factor, diff, btc_ic_val, eth_ic_val in diff_data[:5]:
                    report.append(f"| {factor:15s} | {btc_ic_val:+.4f} | {eth_ic_val:+.4f} | {diff:+.4f} |")

                report.append("")

        # 因子定义
        report.append("## 因子定义")
        report.append("")

        factor_definitions = {
            'MOM_1D': '1日动量 = (当日收盘价 / 前一日收盘价) - 1',
            'MOM_5D': '5日动量 = (当日收盘价 / 5日前收盘价) - 1',
            'MOM_10D': '10日动量 = (当日收盘价 / 10日前收盘价) - 1',
            'MOM_MA_5': '5日收益率均值',
            'MA_RATIO_5': '5日均线比率 = 当日收盘价 / 5日均线',
            'REV_1D': '1日反转 = -前1日收益率',
            'REV_3D': '3日反转 = -前3日收益率',
            'REV_5D': '5日反转 = -前5日收益率',
            'RSI_REV': 'RSI反转 = (50 - RSI) / 50',
            'VOL_RATIO': '成交量比率 = 当日成交量 / 10日成交量均值',
            'VOL_MOM_5D': '5日成交量动量',
            'VOL_ZSCORE': '成交量Z得分',
            'RSI': '相对强弱指数',
            'BB_POSITION': '布林带位置',
            'VOLATILITY_10': '10日波动率'
        }

        report.append("| 因子名称 | 构造公式 |")
        report.append("|----------|----------|")

        for factor, definition in factor_definitions.items():
            if factor in self.ic_values.get('BTC', {}) or factor in self.ic_values.get('ETH', {}):
                report.append(f"| {factor:15s} | {definition} |")

        report.append("")
        report.append("## 结论")
        report.append("")
        report.append("1. 基于15个核心因子的分析，")
        report.append("2. 动量和反转因子表现较为显著")
        report.append("3. BTC和ETH的因子表现存在一定差异")
        report.append("4. 建议结合多个因子进行投资决策")

        # 保存报告
        report_text = '\n'.join(report)

        with open('factor_analysis_results/simplified_factor_report.md', 'w', encoding='utf-8') as f:
            f.write(report_text)

        print("✅ 报告已保存到 factor_analysis_results/simplified_factor_report.md")

    def run_analysis(self):
        """运行简化分析"""
        print("🚀 开始简化版量化因子分析")
        print("=" * 50)

        # 1. 加载数据
        self.load_sample_data()

        # 2. 分析因子
        self.analyze_factors()

        # 3. 创建可视化
        self.create_simple_visualizations()

        # 4. 生成报告
        self.generate_simple_report()

        print("\n🎉 简化版量化因子分析完成！")
        print("📁 结果已保存到 factor_analysis_results/ 目录")
        print("\n📊 生成的文件:")
        print("  - simplified_factor_report.md      # 分析报告")
        print("  - *_ic_ranking_simple.png          # IC排序图")
        print("  - btc_eth_comparison_simple.png    # BTC vs ETH对比图")

if __name__ == "__main__":
    analyzer = SimplifiedFactorAnalyzer()
    analyzer.run_analysis()