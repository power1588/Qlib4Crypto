#!/usr/bin/env python3
"""
快速数据验证脚本 - 检查3个月数据的基本信息
"""

import pandas as pd
import os
from datetime import datetime
import matplotlib.pyplot as plt

def quick_check():
    """快速数据检查"""
    print("🚀 Binance 3个月数据快速检查")
    print("=" * 50)

    # 检查目录结构
    print("📁 检查目录结构...")
    for symbol in ['BTC', 'ETH']:
        path = f"data/binance/spot/{symbol}"
        if os.path.exists(path):
            files = [f for f in os.listdir(path) if f.endswith('.csv')]
            print(f"   ✅ {symbol}: {len(files)} 个文件")
        else:
            print(f"   ❌ {symbol}: 目录不存在")

    # 检查数据完整性
    print("\n📊 数据完整性检查...")
    for symbol in ['BTC', 'ETH']:
        path = f"data/binance/spot/{symbol}"
        if os.path.exists(path):
            files = sorted([f for f in os.listdir(path) if f.endswith('.csv')])

            if files:
                # 时间范围
                first_date = files[0].replace('.csv', '')
                last_date = files[-1].replace('.csv', '')

                try:
                    first_dt = datetime.strptime(f'20{first_date[:2]}-{first_date[2:4]}-{first_date[4:]}', '%Y-%m-%d')
                    last_dt = datetime.strptime(f'20{last_date[:2]}-{last_date[2:4]}-{last_date[4:]}', '%Y-%m-%d')
                    days = (last_dt - first_dt).days + 1
                    print(f"   📅 {symbol}: {first_dt.strftime('%Y-%m-%d')} 到 {last_dt.strftime('%Y-%m-%d')} ({days} 天)")
                except:
                    print(f"   📅 {symbol}: {first_date} 到 {last_date}")

                # 统计记录数
                total_records = 0
                sample_files = files[::len(files)//5] if len(files) > 5 else files  # 采样5个文件

                for file in sample_files:
                    try:
                        df = pd.read_csv(f"{path}/{file}")
                        total_records += len(df)
                    except:
                        pass

                if total_records > 0:
                    avg_per_day = total_records / len(sample_files)
                    estimated_total = avg_per_day * len(files)
                    print(f"   📈 {symbol}: 估计总记录数 ~{estimated_total:,.0f} 条")

    # 检查最新数据
    print("\n🔍 最新数据检查...")
    for symbol in ['BTC', 'ETH']:
        path = f"data/binance/spot/{symbol}"
        if os.path.exists(path):
            files = sorted([f for f in os.listdir(path) if f.endswith('.csv')])
            if files:
                latest_file = files[-1]
                try:
                    df = pd.read_csv(f"{path}/{latest_file}")
                    if len(df) > 0:
                        latest_time = df['datetime'].iloc[-1]
                        latest_price = df['close'].iloc[-1]
                        print(f"   📊 {symbol}: 最新时间 {latest_time}, 价格 {latest_price:.2f}")
                    else:
                        print(f"   📊 {symbol}: 最新文件为空")
                except Exception as e:
                    print(f"   ❌ {symbol}: 读取失败 - {e}")

    # 数据使用示例
    print("\n💡 数据使用示例:")
    print("   # 加载BTC最近一周数据")
    print("   python -c \"")
    print("   import pandas as pd")
    print("   import os")
    print("   path = 'data/binance/spot/BTC'")
    print("   files = sorted([f for f in os.listdir(path) if f.endswith('.csv')])[-7:]")
    print("   all_data = []")
    print("   for file in files:")
    print("       df = pd.read_csv(f'{path}/{file}')")
    print("       all_data.append(df)")
    print("   result = pd.concat(all_data)")
    print("   print(f'总记录数: {len(result)}')")
    print("   print(f'价格范围: {result[\"close\"].min():.2f} - {result[\"close\"].max():.2f}')")
    print("   \"")

if __name__ == "__main__":
    quick_check()