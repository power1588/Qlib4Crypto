#!/usr/bin/env python3
"""
下载过去1年BTC和ETH的真实1分钟K线数据
支持多个数据源和Binance API的分批下载
"""

import pandas as pd
import numpy as np
import ccxt
import time
import os
from datetime import datetime, timedelta
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
from typing import List, Dict, Optional

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RealDataDownloader:
    """真实数据下载器"""

    def __init__(self, base_dir: str = "data"):
        self.base_dir = base_dir
        self.exchange_name = "binance"
        self.binance = ccxt.binance({
            'rateLimit': 1200,  # 限制请求频率
            'enableRateLimit': True,
        })

        # 创建目录结构
        os.makedirs(f"{base_dir}/{self.exchange_name}/spot/BTCUSDT", exist_ok=True)
        os.makedirs(f"{base_dir}/{self.exchange_name}/spot/ETHUSDT", exist_ok=True)

    def get_available_data_sources(self) -> List[str]:
        """检查可用的数据源"""
        sources = []

        # 检查Binance连接
        try:
            self.binance.fetch_ticker('BTC/USDT')
            sources.append("binance_api")
            logger.info("✅ Binance API 连接正常")
        except Exception as e:
            logger.warning(f"❌ Binance API 连接失败: {e}")

        # 检查其他数据源可以在这里添加
        return sources

    def download_binance_historical_data(self, symbol: str, days: int = 365) -> bool:
        """使用Binance API下载历史数据"""
        logger.info(f"开始下载 {symbol} 过去 {days} 天的1分钟数据...")

        try:
            # 转换交易对格式
            binance_symbol = symbol.replace('USDT', '/USDT')

            # 计算时间范围
            end_time = datetime.now()
            start_time = end_time - timedelta(days=days)

            all_data = []
            current_start = int(start_time.timestamp() * 1000)
            end_timestamp = int(end_time.timestamp() * 1000)

            # Binance API限制每次最多返回1000条1分钟数据
            batch_size = 1000
            batch_interval = batch_size * 60 * 1000  # 毫秒

            while current_start < end_timestamp:
                try:
                    logger.info(f"下载 {symbol} 数据: {datetime.fromtimestamp(current_start/1000).strftime('%Y-%m-%d %H:%M')}")

                    # 获取OHLCV数据
                    ohlcv = self.binance.fetch_ohlcv(
                        symbol=binance_symbol,
                        timeframe='1m',
                        since=current_start,
                        limit=batch_size
                    )

                    if not ohlcv:
                        logger.warning(f"没有获取到数据，停止下载 {symbol}")
                        break

                    all_data.extend(ohlcv)

                    # 更新下一次请求的开始时间
                    last_timestamp = ohlcv[-1][0]
                    current_start = last_timestamp + 60 * 1000  # 下一分钟

                    # 限制请求频率
                    time.sleep(0.1)

                except ccxt.NetworkError as e:
                    logger.error(f"网络错误，等待后重试: {e}")
                    time.sleep(5)
                    continue
                except ccxt.ExchangeError as e:
                    logger.error(f"交易所错误: {e}")
                    break
                except Exception as e:
                    logger.error(f"未知错误: {e}")
                    break

            if not all_data:
                logger.error(f"未获取到 {symbol} 的任何数据")
                return False

            # 转换为DataFrame
            df = pd.DataFrame(all_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
            df = df.set_index('datetime')
            df = df.drop('timestamp', axis=1)

            # 数据质量检查
            logger.info(f"数据质量检查 {symbol}:")
            logger.info(f"  - 总记录数: {len(df)}")
            logger.info(f"  - 时间范围: {df.index.min()} 到 {df.index.max()}")
            logger.info(f"  - 缺失值: {df.isnull().sum().sum()}")

            # 按日期保存数据
            success_count = 0
            for date, group in df.groupby(df.index.date):
                filename = date.strftime('%y%m%d') + '.csv'
                filepath = f"{self.base_dir}/{self.exchange_name}/spot/{symbol}/{filename}"

                # 格式化数据
                group_to_save = group.copy()
                group_to_save.index = group_to_save.index.strftime('%Y-%m-%d %H:%M:%S')
                group_to_save.to_csv(filepath)
                success_count += 1

            logger.info(f"✅ {symbol} 数据下载完成，保存了 {success_count} 个文件")
            return True

        except Exception as e:
            logger.error(f"下载 {symbol} 数据时发生错误: {e}")
            return False

    def download_alternative_source(self, symbol: str) -> bool:
        """尝试从其他数据源下载数据"""
        logger.info(f"尝试为 {symbol} 寻找替代数据源...")

        # 这里可以添加其他数据源
        # 例如：Yahoo Finance, Alpha Vantage, CoinGecko等

        # 暂时返回False，表示没有可用的替代数据源
        logger.warning("暂无其他可用的数据源")
        return False

    def validate_downloaded_data(self, symbol: str) -> Dict:
        """验证下载的数据"""
        data_dir = f"{self.base_dir}/{self.exchange_name}/spot/{symbol}"

        if not os.path.exists(data_dir):
            return {"status": "error", "message": "数据目录不存在"}

        files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]

        if not files:
            return {"status": "error", "message": "没有找到数据文件"}

        total_records = 0
        date_range = {"start": None, "end": None}

        for filename in sorted(files):
            filepath = os.path.join(data_dir, filename)
            try:
                df = pd.read_csv(filepath, index_col=0, parse_dates=True)
                total_records += len(df)

                if date_range["start"] is None or df.index.min() < date_range["start"]:
                    date_range["start"] = df.index.min()
                if date_range["end"] is None or df.index.max() > date_range["end"]:
                    date_range["end"] = df.index.max()

            except Exception as e:
                logger.warning(f"读取文件 {filename} 时出错: {e}")

        return {
            "status": "success",
            "files_count": len(files),
            "total_records": total_records,
            "date_range": date_range,
            "expected_days": 365,
            "data_completeness": len(files) / 365 * 100
        }

    def download_all_data(self, symbols: List[str] = None, days: int = 365) -> bool:
        """下载所有数据"""
        if symbols is None:
            symbols = ['BTCUSDT', 'ETHUSDT']

        logger.info("=" * 60)
        logger.info("开始下载真实历史数据")
        logger.info("=" * 60)

        # 检查可用数据源
        available_sources = self.get_available_data_sources()

        if not available_sources:
            logger.error("❌ 没有可用的数据源")
            return False

        success = True
        results = {}

        for symbol in symbols:
            logger.info(f"\n处理交易对: {symbol}")

            # 尝试从Binance下载
            if "binance_api" in available_sources:
                if self.download_binance_historical_data(symbol, days):
                    results[symbol] = "success"
                else:
                    logger.warning(f"Binance下载 {symbol} 失败，尝试其他数据源")
                    if self.download_alternative_source(symbol):
                        results[symbol] = "success_alternative"
                    else:
                        results[symbol] = "failed"
                        success = False
            else:
                # 尝试其他数据源
                if self.download_alternative_source(symbol):
                    results[symbol] = "success_alternative"
                else:
                    results[symbol] = "failed"
                    success = False

        # 验证下载的数据
        logger.info("\n" + "=" * 60)
        logger.info("数据验证结果")
        logger.info("=" * 60)

        for symbol in symbols:
            validation = self.validate_downloaded_data(symbol)
            logger.info(f"\n{symbol}:")
            logger.info(f"  状态: {validation['status']}")
            if validation['status'] == 'success':
                logger.info(f"  文件数量: {validation['files_count']}")
                logger.info(f"  总记录数: {validation['total_records']:,}")
                logger.info(f"  时间范围: {validation['date_range']['start']} 到 {validation['date_range']['end']}")
                logger.info(f"  数据完整性: {validation['data_completeness']:.1f}%")
            else:
                logger.error(f"  错误: {validation['message']}")

        logger.info(f"\n整体下载结果: {'成功' if success else '部分失败'}")
        return success

def main():
    """主函数"""
    print("=" * 80)
    print("🚀 真实历史数据下载器")
    print("=" * 80)
    print("目标: 下载过去1年BTC和ETH的1分钟K线数据")
    print("数据源: Binance API + 备用数据源")
    print("=" * 80)

    # 创建下载器
    downloader = RealDataDownloader()

    # 开始下载
    success = downloader.download_all_data(
        symbols=['BTCUSDT', 'ETHUSDT'],
        days=365
    )

    if success:
        print("\n🎉 数据下载完成！")
        print("数据位置:")
        print("  - BTC: data/binance/spot/BTCUSDT/")
        print("  - ETH: data/binance/spot/ETHUSDT/")
    else:
        print("\n❌ 数据下载失败或部分失败")
        print("请检查网络连接和API限制")

    print("=" * 80)

if __name__ == "__main__":
    main()