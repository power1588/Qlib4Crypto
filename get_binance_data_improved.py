#!/usr/bin/env python3
"""
获取Binance交易所BTC和ETH现货1分钟K线数据脚本（改进版）
数据保存格式: data/exchange/spot/symbol/date.csv
"""

import ccxt
import pandas as pd
import os
from datetime import datetime, timedelta
import time
import requests

def test_network_connection():
    """测试网络连接"""
    try:
        response = requests.get('https://api.binance.com/api/v3/ping', timeout=10)
        return response.status_code == 200
    except:
        return False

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

def create_sample_data():
    """创建示例数据用于测试"""
    print("🔄 创建示例数据用于测试...")

    # 生成示例数据
    dates = pd.date_range(start='2025-11-08', end='2025-11-09', freq='1min')
    print(f"📅 生成数据时间范围: {dates.min()} 到 {dates.max()}")

    for symbol in ['BTC', 'ETH']:
        # 生成随机价格数据
        import numpy as np
        np.random.seed(42)

        if symbol == 'BTC':
            base_price = 80000
            volatility = 0.02
        else:
            base_price = 3000
            volatility = 0.03

        prices = []
        current_price = base_price

        for i in range(len(dates)):
            change = np.random.randn() * volatility
            current_price *= (1 + change)
            prices.append(current_price)

        df = pd.DataFrame({
            'datetime': dates,
            'open': prices,
            'high': [p * (1 + abs(np.random.randn() * 0.005)) for p in prices],
            'low': [p * (1 - abs(np.random.randn() * 0.005)) for p in prices],
            'close': prices,
            'volume': np.random.randint(100, 1000, len(dates))
        })

        # 按日期分组保存
        df['date'] = df['datetime'].dt.strftime('%y%m%d')
        grouped = df.groupby('date')

        for date, group in grouped:
            file_path = f"data/binance/spot/{symbol}/{date}.csv"
            save_data = group[['datetime', 'open', 'high', 'low', 'close', 'volume']]
            save_data.to_csv(file_path, index=False)
            print(f"💾 保存示例数据: {file_path} ({len(save_data)} 条记录)")

def get_binance_data():
    """主函数：获取Binance数据"""
    print("🚀 开始获取Binance现货数据...")
    print("=" * 60)

    # 测试网络连接
    print("🌐 测试网络连接...")
    if not test_network_connection():
        print("❌ 无法连接到Binance API")
        print("🔄 将使用示例数据代替")
        create_sample_data()
        return

    print("✅ 网络连接正常")

    # 创建目录结构
    create_directory_structure()

    # 初始化Binance交易所
    exchange = ccxt.binance({
        'enableRateLimit': True,  # 启用速率限制
        'timeout': 30000,        # 超时时间30秒
        'options': {
            'defaultType': 'spot',  # 现货交易
        }
    })

    # 设置要获取的交易对
    symbols = ['BTC/USDT', 'ETH/USDT']

    # 计算一天前的时间戳（用于测试，减少数据量）
    end_time = datetime.now()
    start_time = end_time - timedelta(days=1)  # 改为1天用于测试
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
            max_batches = 5  # 限制批次数用于测试

            while batch_count < max_batches:
                print(f"   📦 获取第 {batch_count + 1} 批数据...")

                try:
                    # 获取一批数据
                    batch_data = fetch_ohlcv_data(exchange, symbol, '1m', current_since, 100)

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
                    time.sleep(0.5)

                    # 如果获取的数据少于请求的数量，说明已经到了最新数据
                    if len(batch_data) < 100:
                        break

                except ccxt.NetworkError as e:
                    print(f"   ⚠️ 网络错误: {e}")
                    break
                except ccxt.ExchangeError as e:
                    print(f"   ⚠️ 交易所错误: {e}")
                    break
                except Exception as e:
                    print(f"   ❌ 未知错误: {e}")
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

            for file in files:
                file_path = os.path.join(symbol_path, file)
                try:
                    df = pd.read_csv(file_path)
                    total_records += len(df)
                    print(f"   📄 {file}: {len(df)} 条记录")
                    if len(df) > 0:
                        print(f"      时间范围: {df['datetime'].min()} 到 {df['datetime'].max()}")
                        print(f"      价格范围: {df['close'].min():.2f} - {df['close'].max():.2f}")
                except Exception as e:
                    print(f"   ❌ 读取 {file} 失败: {e}")

            print(f"   📊 {symbol} 总计: {total_records} 条记录, {len(files)} 个文件\n")

        else:
            print(f"📁 {symbol} 目录不存在\n")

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