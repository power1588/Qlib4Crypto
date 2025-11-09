#!/usr/bin/env python3
"""
Binance K线数据使用示例
演示如何读取和使用保存的K线数据
"""

import pandas as pd
import os
import matplotlib.pyplot as plt
import numpy as np

def load_symbol_data(symbol, start_date=None, end_date=None):
    """
    加载指定交易对的数据

    Args:
        symbol: 交易对符号 ('BTC' 或 'ETH')
        start_date: 开始日期，格式 'YYMMDD'
        end_date: 结束日期，格式 'YYMMDD'

    Returns:
        合并后的DataFrame
    """
    base_path = f"data/binance/spot/{symbol}"

    if not os.path.exists(base_path):
        print(f"❌ 目录不存在: {base_path}")
        return None

    # 获取所有CSV文件
    files = [f for f in os.listdir(base_path) if f.endswith('.csv')]
    files.sort()

    # 根据日期范围过滤文件
    if start_date:
        files = [f for f in files if f >= f"{start_date}.csv"]
    if end_date:
        files = [f for f in files if f <= f"{end_date}.csv"]

    if not files:
        print(f"❌ 没有找到符合条件的文件")
        return None

    # 读取并合并所有文件
    all_data = []

    for file in files:
        file_path = os.path.join(base_path, file)
        try:
            df = pd.read_csv(file_path)
            df['symbol'] = symbol  # 添加符号列
            all_data.append(df)
            print(f"✅ 加载: {file} ({len(df)} 条记录)")
        except Exception as e:
            print(f"❌ 读取 {file} 失败: {e}")

    if all_data:
        result = pd.concat(all_data, ignore_index=True)
        # 转换datetime列
        result['datetime'] = pd.to_datetime(result['datetime'])
        # 按时间排序
        result = result.sort_values('datetime').reset_index(drop=True)
        print(f"📊 {symbol} 总计: {len(result)} 条记录")
        return result
    else:
        return None

def calculate_basic_stats(df, symbol):
    """计算基本统计信息"""
    print(f"\n📈 {symbol} 基本统计信息:")
    print(f"   数据时间范围: {df['datetime'].min()} 到 {df['datetime'].max()}")
    print(f"   总记录数: {len(df)}")
    print(f"   价格范围: {df['close'].min():.2f} - {df['close'].max():.2f}")
    print(f"   平均价格: {df['close'].mean():.2f}")
    print(f"   价格标准差: {df['close'].std():.2f}")
    print(f"   总成交量: {df['volume'].sum():,.0f}")
    print(f"   平均成交量: {df['volume'].mean():.2f}")

def calculate_returns(df, symbol):
    """计算收益率"""
    df_copy = df.copy()
    df_copy['returns'] = df_copy['close'].pct_change() * 100

    print(f"\n📊 {symbol} 收益率统计:")
    print(f"   平均日收益率: {df_copy['returns'].mean():.4f}%")
    print(f"   收益率标准差: {df_copy['returns'].std():.4f}%")
    print(f"   最大单日涨幅: {df_copy['returns'].max():.4f}%")
    print(f"   最大单日跌幅: {df_copy['returns'].min():.4f}%")

    return df_copy

def plot_price_chart(df, symbol, savefig=False):
    """绘制价格走势图"""
    plt.figure(figsize=(12, 6))

    plt.plot(df['datetime'], df['close'], linewidth=1, label=f'{symbol}/USDT')
    plt.title(f'{symbol} Price Chart (1 Minute)', fontsize=14)
    plt.xlabel('Time', fontsize=12)
    plt.ylabel('Price (USDT)', fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.legend()

    # 格式化x轴
    plt.xticks(rotation=45)
    plt.tight_layout()

    if savefig:
        filename = f"{symbol}_price_chart.png"
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"📊 图表已保存: {filename}")

    plt.show()

def analyze_volume_patterns(df, symbol):
    """分析成交量模式"""
    df_copy = df.copy()
    df_copy['hour'] = df_copy['datetime'].dt.hour

    # 按小时统计平均成交量
    hourly_volume = df_copy.groupby('hour')['volume'].mean()

    print(f"\n📊 {symbol} 成交量时段分析:")
    print(f"   最高成交量时段: {hourly_volume.idxmax()}:00 (平均 {hourly_volume.max():.1f})")
    print(f"   最低成交量时段: {hourly_volume.idxmin()}:00 (平均 {hourly_volume.min():.1f})")

    return hourly_volume

def main():
    """主函数"""
    print("🚀 Binance K线数据分析示例")
    print("=" * 60)

    # 加载数据
    print("📥 加载数据...")

    btc_data = load_symbol_data('BTC')
    eth_data = load_symbol_data('ETH')

    if btc_data is None and eth_data is None:
        print("❌ 没有可用的数据")
        return

    # 分析BTC数据
    if btc_data is not None:
        calculate_basic_stats(btc_data, 'BTC')
        btc_with_returns = calculate_returns(btc_data, 'BTC')

        # 绘制价格图表
        print(f"\n📈 绘制 {BTC} 价格图表...")
        try:
            plot_price_chart(btc_data, 'BTC', savefig=True)
        except Exception as e:
            print(f"⚠️ 绘图失败: {e}")

        # 分析成交量模式
        analyze_volume_patterns(btc_data, 'BTC')

    # 分析ETH数据
    if eth_data is not None:
        calculate_basic_stats(eth_data, 'ETH')
        eth_with_returns = calculate_returns(eth_data, 'ETH')

        # 绘制价格图表
        print(f"\n📈 绘制 {ETH} 价格图表...")
        try:
            plot_price_chart(eth_data, 'ETH', savefig=True)
        except Exception as e:
            print(f"⚠️ 绘图失败: {e}")

        # 分析成交量模式
        analyze_volume_patterns(eth_data, 'ETH')

    # 相关性分析（如果两个数据都有）
    if btc_data is not None and eth_data is not None:
        print(f"\n🔗 BTC-ETH 相关性分析:")

        # 确保时间对齐
        btc_aligned = btc_data.set_index('datetime')['close']
        eth_aligned = eth_data.set_index('datetime')['close']

        # 找到共同的时间点
        common_times = btc_aligned.index.intersection(eth_aligned.index)

        if len(common_times) > 0:
            btc_common = btc_aligned.loc[common_times]
            eth_common = eth_aligned.loc[common_times]

            correlation = btc_common.corr(eth_common)
            print(f"   价格相关系数: {correlation:.4f}")

            # 计算BTC相对于ETH的价格比率
            ratio = btc_common / eth_common
            print(f"   平均 BTC/ETH 比率: {ratio.mean():.2f}")
            print(f"   BTC/ETH 比率范围: {ratio.min():.2f} - {ratio.max():.2f}")

    print(f"\n✅ 分析完成！")
    print(f"💡 数据文件保存在 data/binance/spot/ 目录下")
    print(f"📂 文件格式: data/binance/spot/SYMBOL/YYMMDD.csv")

if __name__ == "__main__":
    main()