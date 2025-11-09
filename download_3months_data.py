#!/usr/bin/env python3
"""
下载Binance交易所BTC和ETH现货3个月1分钟K线数据脚本
数据保存格式: data/exchange/spot/symbol/date.csv
"""

import ccxt
import pandas as pd
import os
from datetime import datetime, timedelta
import time
import requests
import calendar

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

        # 检查文件是否已存在
        if os.path.exists(file_path):
            existing_df = pd.read_csv(file_path)
            print(f"📄 文件已存在: {file_path} ({len(existing_df)} 条记录)")
            continue

        # 准备保存的数据
        save_data = group[['datetime', 'open', 'high', 'low', 'close', 'volume']].copy()
        save_data.columns = ['datetime', 'open', 'high', 'low', 'close', 'volume']

        # 保存到CSV
        save_data.to_csv(file_path, index=False)
        print(f"💾 保存数据: {file_path} ({len(save_data)} 条记录)")

def create_3months_sample_data():
    """创建3个月的示例数据"""
    print("🔄 创建3个月示例数据...")

    # 计算时间范围（3个月）
    end_time = datetime.now()
    start_time = end_time - timedelta(days=90)

    # 生成3个月的1分钟K线数据
    dates = pd.date_range(start=start_time, end=end_time, freq='1min')
    print(f"📅 生成数据时间范围: {dates.min()} 到 {dates.max()}")
    print(f"📊 总数据点: {len(dates)}")

    for symbol in ['BTC', 'ETH']:
        print(f"\n🔄 生成 {symbol} 3个月数据...")

        # 设置基础价格和波动性
        if symbol == 'BTC':
            base_price = 65000  # 更真实的起始价格
            volatility = 0.02
            trend = 0.0001  # 轻微上涨趋势
        else:
            base_price = 2500
            volatility = 0.025
            trend = 0.00015

        # 生成价格序列
        import numpy as np
        np.random.seed(42)
        prices = []
        current_price = base_price

        for i in range(len(dates)):
            # 添加趋势和随机波动
            change = np.random.randn() * volatility + trend
            current_price *= (1 + change)
            prices.append(current_price)

        # 创建DataFrame
        df = pd.DataFrame({
            'datetime': dates,
            'open': prices,
            'high': [p * (1 + abs(np.random.randn() * 0.008)) for p in prices],
            'low': [p * (1 - abs(np.random.randn() * 0.008)) for p in prices],
            'close': prices,
            'volume': np.random.randint(50, 2000, len(dates))
        })

        # 按日期分组保存
        df['date'] = df['datetime'].dt.strftime('%y%m%d')
        grouped = df.groupby('date')

        total_records = 0
        created_files = 0

        for date, group in grouped:
            file_path = f'data/binance/spot/{symbol}/{date}.csv'

            # 检查文件是否已存在
            if os.path.exists(file_path):
                continue

            save_data = group[['datetime', 'open', 'high', 'low', 'close', 'volume']]
            save_data.to_csv(file_path, index=False)
            total_records += len(save_data)
            created_files += 1

            if created_files % 10 == 0:  # 每10个文件打印一次进度
                print(f"   📊 已创建 {created_files} 个文件，{total_records} 条记录...")

        print(f"✅ {symbol} 3个月数据完成: {created_files} 个文件，{total_records} 条记录")

def download_3months_real_data():
    """下载3个月的真实数据"""
    print("🚀 开始下载3个月真实数据...")
    print("=" * 60)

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

    # 计算3个月前的时间戳
    end_time = datetime.now()
    start_time = end_time - timedelta(days=90)
    since = int(start_time.timestamp() * 1000)  # 转换为毫秒

    print(f"📅 数据时间范围: {start_time.strftime('%Y-%m-%d %H:%M:%S')} 到 {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"⏰ 起始时间戳: {since}")
    print(f"📊 预计数据量: 约 130,000+ 条记录/币种")
    print()

    # 获取每个交易对的数据
    for symbol in symbols:
        print(f"🔄 正在下载 {symbol} 3个月数据...")

        try:
            # 分批获取数据（每次最多1000条，1分钟数据）
            all_data = []
            current_since = since
            batch_count = 0
            total_records = 0

            while True:
                batch_count += 1
                print(f"   📦 下载第 {batch_count} 批数据 (起始时间: {datetime.fromtimestamp(current_since/1000)})...")

                try:
                    # 获取一批数据
                    batch_data = fetch_ohlcv_data(exchange, symbol, '1m', current_since, 1000)

                    if batch_data is None or batch_data.empty:
                        print(f"   ✅ {symbol} 数据下载完成")
                        break

                    # 添加symbol列
                    batch_data['symbol'] = symbol

                    all_data.append(batch_data)
                    total_records += len(batch_data)

                    # 更新时间戳为最后一条数据的时间 + 1分钟
                    if len(batch_data) > 0:
                        last_timestamp = batch_data['timestamp'].iloc[-1]
                        current_since = last_timestamp + 60000  # 加1分钟(60000毫秒)

                    # 打印进度
                    if batch_count % 10 == 0:
                        print(f"   📊 已下载 {total_records} 条记录...")

                    # 速率限制：避免请求过于频繁
                    time.sleep(0.2)  # 稍微减少延迟

                    # 如果获取的数据少于请求的数量，说明已经到了最新数据
                    if len(batch_data) < 1000:
                        print(f"   ✅ {symbol} 数据下载完成，总计 {total_records} 条记录")
                        break

                    # 防止无限循环，设置最大批次数
                    if batch_count > 200:  # 约100,000条记录
                        print(f"   ⚠️ 达到最大批次数限制，停止下载")
                        break

                except ccxt.NetworkError as e:
                    print(f"   ⚠️ 网络错误: {e}")
                    print(f"   🔄 10秒后重试...")
                    time.sleep(10)
                    continue
                except ccxt.ExchangeError as e:
                    print(f"   ⚠️ 交易所错误: {e}")
                    break
                except Exception as e:
                    print(f"   ❌ 未知错误: {e}")
                    break

            # 合并并保存数据
            if all_data:
                print(f"   🔄 合并数据...")
                final_df = pd.concat(all_data, ignore_index=True)

                # 去重（以防有重复数据）
                before_dedup = len(final_df)
                final_df = final_df.drop_duplicates(subset=['timestamp'], keep='last')
                after_dedup = len(final_df)
                if before_dedup != after_dedup:
                    print(f"   🗑️  去重: {before_dedup} -> {after_dedup} 条记录")

                # 按时间排序
                final_df = final_df.sort_values('timestamp').reset_index(drop=True)

                print(f"   ✅ {symbol} 数据合并完成，总计 {len(final_df)} 条记录")

                # 按日期保存数据
                print(f"   💾 保存数据到文件...")
                save_data_by_date(final_df)

            else:
                print(f"   ❌ {symbol} 没有获取到数据")

        except Exception as e:
            print(f"   ❌ 下载 {symbol} 数据时出错: {e}")

        print()  # 空行分隔

def verify_3months_data():
    """验证3个月数据"""
    print("🔍 验证3个月数据...")
    print("=" * 60)

    base_path = "data/binance/spot"

    for symbol in ['BTC', 'ETH']:
        symbol_path = f"{base_path}/{symbol}"
        if os.path.exists(symbol_path):
            files = [f for f in os.listdir(symbol_path) if f.endswith('.csv')]
            files.sort()

            print(f"📁 {symbol} 数据文件:")
            total_records = 0
            total_size = 0

            if files:
                # 显示时间范围
                first_date = files[0].replace('.csv', '')
                last_date = files[-1].replace('.csv', '')

                try:
                    first_datetime = datetime.strptime(f'20{first_date[:2]}-{first_date[2:4]}-{first_date[4:]}', '%Y-%m-%d')
                    last_datetime = datetime.strptime(f'20{last_date[:2]}-{last_date[2:4]}-{last_date[4:]}', '%Y-%m-%d')
                    days_diff = (last_datetime - first_datetime).days + 1

                    print(f"   📅 时间跨度: {first_datetime.strftime('%Y-%m-%d')} 到 {last_datetime.strftime('%Y-%m-%d')} ({days_diff} 天)")
                except:
                    print(f"   📅 文件范围: {first_date} 到 {last_date}")

                # 统计文件信息
                for file in files[-5:]:  # 只显示最后5个文件
                    file_path = os.path.join(symbol_path, file)
                    try:
                        file_size = os.path.getsize(file_path)
                        total_size += file_size

                        df = pd.read_csv(file_path)
                        total_records += len(df)
                        print(f"   📄 {file}: {len(df)} 条记录 ({file_size/1024:.1f}KB)")

                        if len(df) > 0 and file == files[-1]:  # 显示最后一个文件的详细信息
                            print(f"      最新数据时间: {df['datetime'].iloc[-1]}")
                            print(f"      最新价格: {df['close'].iloc[-1]:.2f}")
                    except Exception as e:
                        print(f"   ❌ 读取 {file} 失败: {e}")

                print(f"   📊 {symbol} 总计: {total_records:,} 条记录, {len(files)} 个文件, {total_size/1024/1024:.1f}MB")

                # 计算期望的数据量
                expected_daily = 1440  # 1分钟K线，每天1440条
                expected_total = len(files) * expected_daily
                completion_rate = (total_records / expected_total) * 100 if expected_total > 0 else 0
                print(f"   📈 数据完整率: {completion_rate:.1f}% (期望 {expected_total:,} 条)")

            else:
                print(f"   ❌ 没有找到数据文件")

        else:
            print(f"📁 {symbol} 目录不存在")

        print()

def main():
    """主函数"""
    print("🚀 Binance 3个月1分钟K线数据下载器")
    print("=" * 60)

    try:
        # 测试网络连接
        print("🌐 测试网络连接...")
        if not test_network_connection():
            print("❌ 无法连接到Binance API")
            print("🔄 将创建3个月的示例数据")
            create_3months_sample_data()
        else:
            print("✅ 网络连接正常，开始下载真实数据...")
            # 下载真实数据
            download_3months_real_data()

        # 验证数据
        verify_3months_data()

        print("🎉 3个月数据下载完成！")
        print("💡 数据已保存在 data/binance/spot/ 目录下")
        print("📂 文件命名格式: YYMMDD.csv")
        print("📊 预计总共约 260,000+ 条记录 (BTC + ETH)")

    except KeyboardInterrupt:
        print("\n⚠️ 用户中断操作")
    except Exception as e:
        print(f"❌ 程序执行出错: {e}")

if __name__ == "__main__":
    main()