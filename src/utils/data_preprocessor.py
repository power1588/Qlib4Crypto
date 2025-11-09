"""
数据预处理工具
用于清洗和准备1分钟K线数据
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

class DataPreprocessor:
    """数据预处理器"""

    def __init__(self):
        self.required_columns = ['open', 'high', 'low', 'close', 'volume']
        self.datetime_column = 'datetime'

    def load_data_from_directory(self, data_dir: str, symbol: str) -> pd.DataFrame:
        """
        从目录加载多个CSV文件并合并

        Parameters:
        -----------
        data_dir : str
            数据目录路径
        symbol : str
            交易对符号

        Returns:
        --------
        pd.DataFrame
            合并后的数据
        """
        import glob
        import os

        pattern = os.path.join(data_dir, f"{symbol}/*.csv")
        files = sorted(glob.glob(pattern))

        if not files:
            raise ValueError(f"在目录 {data_dir}/{symbol} 中没有找到数据文件")

        dfs = []
        for file in files:
            try:
                df = pd.read_csv(file, index_col=0, parse_dates=True)
                if not df.empty:
                    dfs.append(df)
            except Exception as e:
                print(f"读取文件 {file} 时出错: {e}")
                continue

        if not dfs:
            raise ValueError("没有成功读取任何数据文件")

        # 合并所有数据
        combined_df = pd.concat(dfs, ignore_index=False)
        combined_df = combined_df.sort_index()

        # 去除重复的时间戳
        combined_df = combined_df[~combined_df.index.duplicated(keep='first')]

        return combined_df

    def validate_data(self, data: pd.DataFrame) -> Dict:
        """
        验证数据质量

        Parameters:
        -----------
        data : pd.DataFrame
            要验证的数据

        Returns:
        --------
        Dict
            验证结果
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'statistics': {}
        }

        # 检查必需列
        missing_columns = [col for col in self.required_columns if col not in data.columns]
        if missing_columns:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"缺少必需列: {missing_columns}")

        # 检查数据类型
        for col in self.required_columns:
            if col in data.columns:
                if not pd.api.types.is_numeric_dtype(data[col]):
                    validation_result['warnings'].append(f"列 {col} 不是数值类型")

        # 检查缺失值
        missing_values = data[self.required_columns].isnull().sum()
        if missing_values.any():
            validation_result['warnings'].append(f"存在缺失值: {missing_values[missing_values > 0].to_dict()}")

        # 检查异常值
        for col in ['open', 'high', 'low', 'close']:
            if col in data.columns:
                if (data[col] <= 0).any():
                    validation_result['warnings'].append(f"列 {col} 存在非正值")

        if 'volume' in data.columns:
            if (data['volume'] < 0).any():
                validation_result['warnings'].append("成交量存在负值")

        # 检查OHLC逻辑
        if all(col in data.columns for col in ['open', 'high', 'low', 'close']):
            # High应该是最高价
            invalid_high = data['high'] < data[['open', 'low', 'close']].max(axis=1)
            if invalid_high.any():
                validation_result['warnings'].append(f"存在 {invalid_high.sum()} 行的高价不是最高价")

            # Low应该是最低价
            invalid_low = data['low'] > data[['open', 'high', 'close']].min(axis=1)
            if invalid_low.any():
                validation_result['warnings'].append(f"存在 {invalid_low.sum()} 行的低价不是最低价")

        # 统计信息
        validation_result['statistics'] = {
            'total_records': len(data),
            'date_range': {
                'start': data.index.min() if not data.empty else None,
                'end': data.index.max() if not data.empty else None
            },
            'missing_days': self._check_missing_days(data),
            'duplicate_records': data.index.duplicated().sum()
        }

        return validation_result

    def _check_missing_days(self, data: pd.DataFrame) -> Dict:
        """检查缺失的交易日"""
        if data.empty:
            return {'missing_days_count': 0, 'missing_days_list': []}

        date_range = pd.date_range(start=data.index.min(), end=data.index.max(), freq='D')
        actual_days = data.index.date
        missing_days = [d for d in date_range.date if d not in actual_days]

        return {
            'missing_days_count': len(missing_days),
            'missing_days_list': missing_days[:10]  # 只返回前10个缺失日期
        }

    def clean_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        清洗数据

        Parameters:
        -----------
        data : pd.DataFrame
            原始数据

        Returns:
        --------
        pd.DataFrame
            清洗后的数据
        """
        cleaned_data = data.copy()

        # 去除重复的时间戳
        cleaned_data = cleaned_data[~cleaned_data.index.duplicated(keep='first')]

        # 处理缺失值
        # 对于价格数据，使用前向填充
        price_columns = ['open', 'high', 'low', 'close']
        for col in price_columns:
            if col in cleaned_data.columns:
                cleaned_data[col] = cleaned_data[col].fillna(method='ffill')
                cleaned_data[col] = cleaned_data[col].fillna(method='bfill')

        # 对于成交量，使用0填充
        if 'volume' in cleaned_data.columns:
            cleaned_data['volume'] = cleaned_data['volume'].fillna(0)

        # 处理异常值
        # 确保OHLC的逻辑关系正确
        if all(col in cleaned_data.columns for col in ['open', 'high', 'low', 'close']):
            # 修正高价不等于最高价的情况
            max_prices = cleaned_data[['open', 'low', 'close']].max(axis=1)
            cleaned_data['high'] = np.maximum(cleaned_data['high'], max_prices)

            # 修正低价不等于最低价的情况
            min_prices = cleaned_data[['open', 'high', 'close']].min(axis=1)
            cleaned_data['low'] = np.minimum(cleaned_data['low'], min_prices)

        # 处理负价格和零价格
        for col in price_columns:
            if col in cleaned_data.columns:
                # 将负值和零替换为前一个有效值
                invalid_mask = cleaned_data[col] <= 0
                if invalid_mask.any():
                    cleaned_data.loc[invalid_mask, col] = np.nan
                    cleaned_data[col] = cleaned_data[col].fillna(method='ffill')

        # 处理负成交量
        if 'volume' in cleaned_data.columns:
            negative_volume = cleaned_data['volume'] < 0
            if negative_volume.any():
                cleaned_data.loc[negative_volume, 'volume'] = 0

        # 按时间排序
        cleaned_data = cleaned_data.sort_index()

        # 移除极端异常值（使用IQR方法）
        for col in price_columns + ['volume']:
            if col in cleaned_data.columns:
                Q1 = cleaned_data[col].quantile(0.25)
                Q3 = cleaned_data[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 3 * IQR
                upper_bound = Q3 + 3 * IQR

                # 标记极端异常值
                extreme_outliers = (cleaned_data[col] < lower_bound) | (cleaned_data[col] > upper_bound)
                if extreme_outliers.any():
                    # 用前后值的平均值替换极端异常值
                    cleaned_data.loc[extreme_outliers, col] = cleaned_data[col].rolling(3, center=True).mean()
                    # 如果中心窗口仍为NaN，使用前向填充
                    cleaned_data[col] = cleaned_data[col].fillna(method='ffill')

        return cleaned_data

    def add_basic_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        添加基础特征

        Parameters:
        -----------
        data : pd.DataFrame
            基础OHLCV数据

        Returns:
        --------
        pd.DataFrame
            添加基础特征后的数据
        """
        enhanced_data = data.copy()

        # 基础收益率
        enhanced_data['returns'] = enhanced_data['close'].pct_change()
        enhanced_data['log_returns'] = np.log(enhanced_data['close'] / enhanced_data['close'].shift(1))

        # 价格变化
        enhanced_data['price_change'] = enhanced_data['close'].diff()
        enhanced_data['price_change_pct'] = enhanced_data['returns'] * 100

        # 成交量变化
        enhanced_data['volume_change'] = enhanced_data['volume'].diff()
        enhanced_data['volume_change_pct'] = enhanced_data['volume'].pct_change()

        # 价格区间
        enhanced_data['price_range'] = enhanced_data['high'] - enhanced_data['low']
        enhanced_data['price_range_pct'] = enhanced_data['price_range'] / enhanced_data['close']

        # 开收盘价差
        enhanced_data['open_close_spread'] = enhanced_data['close'] - enhanced_data['open']
        enhanced_data['open_close_spread_pct'] = enhanced_data['open_close_spread'] / enhanced_data['open']

        # 时间特征
        enhanced_data['hour'] = enhanced_data.index.hour
        enhanced_data['minute'] = enhanced_data.index.minute
        enhanced_data['day_of_week'] = enhanced_data.index.dayofweek
        enhanced_data['is_trading_time'] = ((enhanced_data['hour'] >= 9) & (enhanced_data['hour'] <= 15)).astype(int)

        return enhanced_data

    def resample_data(self, data: pd.DataFrame, frequency: str = '1T') -> pd.DataFrame:
        """
        重采样数据

        Parameters:
        -----------
        data : pd.DataFrame
            原始数据
        frequency : str
            重采样频率，默认为1分钟

        Returns:
        --------
        pd.DataFrame
            重采样后的数据
        """
        resampled = data.resample(frequency).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).dropna()

        return resampled

    def filter_trading_hours(self, data: pd.DataFrame,
                           start_hour: int = 0, end_hour: int = 23) -> pd.DataFrame:
        """
        过滤交易时间

        Parameters:
        -----------
        data : pd.DataFrame
            原始数据
        start_hour : int
            开始小时
        end_hour : int
            结束小时

        Returns:
        --------
        pd.DataFrame
            过滤后的数据
        """
        mask = (data.index.hour >= start_hour) & (data.index.hour <= end_hour)
        return data[mask]

    def get_preprocessing_summary(self, original_data: pd.DataFrame,
                                processed_data: pd.DataFrame) -> Dict:
        """
        获取预处理摘要

        Parameters:
        -----------
        original_data : pd.DataFrame
            原始数据
        processed_data : pd.DataFrame
            处理后数据

        Returns:
        --------
        Dict
            预处理摘要
        """
        return {
            'original_records': len(original_data),
            'processed_records': len(processed_data),
            'records_removed': len(original_data) - len(processed_data),
            'removal_percentage': (len(original_data) - len(processed_data)) / len(original_data) * 100,
            'original_date_range': {
                'start': original_data.index.min() if not original_data.empty else None,
                'end': original_data.index.max() if not original_data.empty else None
            },
            'processed_date_range': {
                'start': processed_data.index.min() if not processed_data.empty else None,
                'end': processed_data.index.max() if not processed_data.empty else None
            }
        }