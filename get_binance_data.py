#!/usr/bin/env python3
"""
获取Binance交易所BTC和ETH现货1分钟K线数据脚本
数据保存格式: data/exchange/spot/symbol/date.csv
"""

import ccxt
import pandas as pd
import os
from datetime import datetime, timedelta
import time

def create_directory_structure(base_path="data"):
    """创建数据目录结构"""
    directories = [
        f"{base_path}/binance/spot/BTC",
        f"{base_path}/binance/spot/ETH"
    ]

    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ 创建目录: {directory}")

def fetch_ohlcv_data(exchange, symbol, timeframe='1m', since=None, limit=1000):
    """获取OHLCV数据"""
    try:
        # 获取OHLCV数据
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since, limit)

        # 转换为DataFrame
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        # 转换时间戳
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
        df['date'] = df['datetime'].dt.strftime('%y%m%d')

        print(f"✅ 获取到 {len(df)} 条数据，时间范围: {df['datetime'].min()} 到 {df['datetime'].max()}")
        return df

    except Exception as e:
        print(f"❌ 获取数据失败: {e}")
        return None

def save_data_by_date(df, base_path="data"):
    """按日期保存数据"""
    if df is None or df.empty:
        return

    # 按日期分组
    grouped = df.groupby('date')

    for date, group in grouped:
        # 确定保存路径
        symbol = group.iloc[0]['symbol']

        # 从symbol中提取基础符号 (如BTC/USDT -> BTC)
        base_symbol = symbol.split('/')[0]

        file_path = f"{base_path}/binance/spot/{base_symbol}/{date}.csv"

        # 准备保存的数据
        save_data = group[['datetime', 'open', 'high', 'low', 'close', 'volume']].copy()
        save_data.columns = ['datetime', 'open', 'high', 'low', 'close', 'volume']

        # 保存到CSV
        save_data.to_csv(file_path, index=False)
        print(f"💾 保存数据: {file_path} ({len(save_data)} 条记录)")

def get_binance_data():
    """主函数：获取Binance数据"""
    print("🚀 开始获取Binance现货数据...")
    print("=" * 60)

    # 创建目录结构
    create_directory_structure()

    # 初始化Binance交易所
    exchange = ccxt.binance({
        'enableRateLimit': True,  # 启用速率限制
        'timeout': 30000,        # 超时时间30秒
    })

    # 设置要获取的交易对
    symbols = ['BTC/USDT', 'ETH/USDT']

    # 计算一个月前的时间戳
    end_time = datetime.now()
    start_time = end_time - timedelta(days=30)
    since = int(start_time.timestamp() * 1000)  # 转换为毫秒

    print(f"📅 数据时间范围: {start_time.strftime('%Y-%m-%d %H:%M:%S')} 到 {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"⏰ 起始时间戳: {since}")
    print()

    # 获取每个交易对的数据
    for symbol in symbols:
        print(f"🔄 正在获取 {symbol} 数据...")

        try:
            # 分批获取数据（每次最多1000条）
            all_data = []
            current_since = since
            batch_count = 0

            while True:
                print(f"   📦 获取第 {batch_count + 1} 批数据...")

                # 获取一批数据
                batch_data = fetch_ohlcv_data(exchange, symbol, '1m', current_since, 1000)

                if batch_data is None or batch_data.empty:
                    break

                # 添加symbol列
                batch_data['symbol'] = symbol

                all_data.append(batch_data)

                # 更新时间戳为最后一条数据的时间 + 1分钟
                if len(batch_data) > 0:
                    last_timestamp = batch_data['timestamp'].iloc[-1]
                    current_since = last_timestamp + 60000  # 加1分钟(60000毫秒)

                batch_count += 1

                # 速率限制：避免请求过于频繁
                time.sleep(0.1)

                # 如果获取的数据少于1000条，说明已经到了最新数据
                if len(batch_data) < 1000:
                    break

            # 合并所有数据
            if all_data:
                final_df = pd.concat(all_data, ignore_index=True)

                # 去重（以防有重复数据）
                final_df = final_df.drop_duplicates(subset=['timestamp'], keep='last')

                # 按时间排序
                final_df = final_df.sort_values('timestamp').reset_index(drop=True)

                print(f"   ✅ {symbol} 数据获取完成，总计 {len(final_df)} 条记录")

                # 按日期保存数据
                save_data_by_date(final_df)

            else:
                print(f"   ❌ {symbol} 没有获取到数据")

        except Exception as e:
            print(f"   ❌ 获取 {symbol} 数据时出错: {e}")

        print()  # 空行分隔

def verify_data():
    """验证保存的数据"""
    print("🔍 验证保存的数据...")
    print("=" * 60)

    base_path = "data/binance/spot"

    for symbol in ['BTC', 'ETH']:
        symbol_path = f"{base_path}/{symbol}"
        if os.path.exists(symbol_path):
            files = [f for f in os.listdir(symbol_path) if f.endswith('.csv')]
            files.sort()

            print(f"📁 {symbol} 数据文件:")
            total_records = 0

            for file in files[:5]:  # 只显示前5个文件
                file_path = os.path.join(symbol_path, file)
                try:
                    df = pd.read_csv(file_path)
                    total_records += len(df)
                    print(f"   📄 {file}: {len(df)} 条记录")
                    if len(df) > 0:
                        print(f"      时间范围: {df['datetime'].min()} 到 {df['datetime'].max()}")
                except Exception as e:
                    print(f"   ❌ 读取 {file} 失败: {e}")

            if len(files) > 5:
                print(f"   ... 还有 {len(files) - 5} 个文件")

            print(f"   📊 {symbol} 总计: {total_records} 条记录, {len(files)} 个文件\n")

def main():
    """主函数"""
    try:
        # 获取数据
        get_binance_data()

        # 验证数据
        verify_data()

        print("🎉 数据获取完成！")
        print("💡 数据已保存在 data/binance/spot/ 目录下")
        print("📂 文件命名格式: YYMMDD.csv (如: 251109.csv)")

    except KeyboardInterrupt:
        print("\n⚠️ 用户中断操作")
    except Exception as e:
        print(f"❌ 程序执行出错: {e}")

if __name__ == "__main__":
    main()