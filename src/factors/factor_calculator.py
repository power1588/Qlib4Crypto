"""
高频因子计算器
支持150个1分钟高频因子的计算和分析
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

class HighFrequencyFactorCalculator:
    """高频因子计算器 - 150个1分钟因子"""

    def __init__(self):
        self.factor_names = []
        self.factor_categories = {
            'momentum': [],  # 动量因子
            'reversal': [],  # 反转因子
            'volume': [],    # 成交量因子
            'technical': [], # 技术指标因子
            'volatility': [], # 波动率因子
            'microstructure': []  # 市场微观结构因子
        }

    def calculate_all_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算所有150个高频因子

        Parameters:
        -----------
        data : pd.DataFrame
            包含OHLCV列的1分钟K线数据

        Returns:
        --------
        pd.DataFrame
            包含所有150个因子的DataFrame
        """
        factors = pd.DataFrame(index=data.index)

        # 1. 50个重新设计的1分钟量价因子
        momentum_factors = self._calculate_momentum_factors(data)
        reversal_factors = self._calculate_reversal_factors(data)
        volume_factors = self._calculate_volume_factors(data)
        technical_factors = self._calculate_technical_factors(data)
        volatility_factors = self._calculate_volatility_factors(data)

        # 2. 100个高级因子
        advanced_factors = self._calculate_advanced_factors(data)

        # 合并所有因子
        all_factors = pd.concat([
            momentum_factors,
            reversal_factors,
            volume_factors,
            technical_factors,
            volatility_factors,
            advanced_factors
        ], axis=1)

        return all_factors

    def _calculate_momentum_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算动量类因子 (10个)"""
        factors = pd.DataFrame(index=data.index)

        # 1. 1分钟收益率
        factors['momentum_1min'] = data['close'].pct_change()

        # 2. 3分钟动量
        factors['momentum_3min'] = data['close'].pct_change(3)

        # 3. 5分钟动量
        factors['momentum_5min'] = data['close'].pct_change(5)

        # 4. 10分钟动量
        factors['momentum_10min'] = data['close'].pct_change(10)

        # 5. 15分钟动量
        factors['momentum_15min'] = data['close'].pct_change(15)

        # 6. 30分钟动量
        factors['momentum_30min'] = data['close'].pct_change(30)

        # 7. 60分钟动量
        factors['momentum_60min'] = data['close'].pct_change(60)

        # 8. 动量强度 (5分钟平均动量)
        factors['momentum_strength'] = data['close'].pct_change().rolling(5).mean()

        # 9. 动量加速度 (动量的变化)
        factors['momentum_acceleration'] = factors['momentum_5min'].diff()

        # 10. 相对动量 (相对于30分钟平均)
        factors['relative_momentum'] = factors['momentum_5min'] / factors['momentum_30min'].rolling(5).mean()

        # 更新因子分类
        self.factor_categories['momentum'] = list(factors.columns)

        return factors

    def _calculate_reversal_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算反转类因子 (10个)"""
        factors = pd.DataFrame(index=data.index)

        # 1. 1分钟反转
        factors['reversal_1min'] = -data['close'].pct_change()

        # 2. 3分钟反转
        factors['reversal_3min'] = -data['close'].pct_change(3)

        # 3. 5分钟反转
        factors['reversal_5min'] = -data['close'].pct_change(5)

        # 4. 15分钟反转
        factors['reversal_15min'] = -data['close'].pct_change(15)

        # 5. 短期反转强度
        factors['short_reversal_strength'] = -(data['close'].pct_change().rolling(3).mean())

        # 6. 长期反转强度
        factors['long_reversal_strength'] = -(data['close'].pct_change().rolling(15).mean())

        # 7. 价格偏离度 (相对于20分钟均线)
        factors['price_deviation'] = (data['close'] - data['close'].rolling(20).mean()) / data['close'].rolling(20).mean()

        # 8. 高低价反转信号
        factors['hl_reversal'] = (data['high'] - data['low']) / data['close']

        # 9. 收盘价位置反转
        factors['close_position'] = (data['close'] - data['low']) / (data['high'] - data['low'])
        factors['close_position_reversal'] = 1 - factors['close_position']

        # 10. 成交量加权反转
        factors['volume_weighted_reversal'] = -data['close'].pct_change() * data['volume']

        # 11. 多时间框架反转信号
        factors['multi_timeframe_reversal'] = (
            factors['reversal_3min'] + factors['reversal_5min'] + factors['reversal_15min']
        ) / 3

        self.factor_categories['reversal'] = list(factors.columns)

        return factors

    def _calculate_volume_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算成交量类因子 (10个)"""
        factors = pd.DataFrame(index=data.index)

        # 1. 1分钟成交量变化率
        factors['volume_change_1min'] = data['volume'].pct_change()

        # 2. 5分钟成交量均值
        factors['volume_ma_5'] = data['volume'].rolling(5).mean()

        # 3. 10分钟成交量均值
        factors['volume_ma_10'] = data['volume'].rolling(10).mean()

        # 4. 成交量相对强度
        factors['volume_relative_strength'] = data['volume'] / factors['volume_ma_10']

        # 5. 价量相关性 (5分钟窗口)
        factors['price_volume_corr_5'] = (
            data['close'].pct_change().rolling(5).corr(data['volume'].pct_change())
        )

        # 6. 成交量波动率
        factors['volume_volatility'] = data['volume'].pct_change().rolling(10).std()

        # 7. 买卖压力指标
        factors['buy_pressure'] = (data['close'] - data['low']) / (data['high'] - data['low']) * data['volume']
        factors['sell_pressure'] = (data['high'] - data['close']) / (data['high'] - data['low']) * data['volume']

        # 8. 净买卖压力
        factors['net_pressure'] = factors['buy_pressure'] - factors['sell_pressure']

        # 9. 成交量加权价格 (VWAP)
        factors['vwap'] = (data['close'] * data['volume']).rolling(5).sum() / data['volume'].rolling(5).sum()
        factors['vwap_deviation'] = (data['close'] - factors['vwap']) / factors['vwap']

        # 10. 成交量能量指标
        factors['volume_energy'] = data['volume'] * np.abs(data['close'].pct_change())

        self.factor_categories['volume'] = list(factors.columns)

        return factors

    def _calculate_technical_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标类因子 (10个)"""
        factors = pd.DataFrame(index=data.index)

        # 1. RSI (14周期)
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        factors['rsi_14'] = 100 - (100 / (1 + rs))

        # 2. 布林带位置
        sma_20 = data['close'].rolling(20).mean()
        std_20 = data['close'].rolling(20).std()
        factors['bollinger_upper'] = sma_20 + 2 * std_20
        factors['bollinger_lower'] = sma_20 - 2 * std_20
        factors['bollinger_position'] = (data['close'] - factors['bollinger_lower']) / (factors['bollinger_upper'] - factors['bollinger_lower'])

        # 3. MACD信号
        ema_12 = data['close'].ewm(span=12).mean()
        ema_26 = data['close'].ewm(span=26).mean()
        macd = ema_12 - ema_26
        signal = macd.ewm(span=9).mean()
        factors['macd_signal'] = macd - signal

        # 4. 顺势指标 (CCI)
        tp = (data['high'] + data['low'] + data['close']) / 3
        sma_tp = tp.rolling(20).mean()
        mad = tp.rolling(20).apply(lambda x: np.abs(x - x.mean()).mean())
        factors['cci'] = (tp - sma_tp) / (0.015 * mad)

        # 5. 随机指标
        low_14 = data['low'].rolling(14).min()
        high_14 = data['high'].rolling(14).max()
        factors['stoch_k'] = 100 * (data['close'] - low_14) / (high_14 - low_14)
        factors['stoch_d'] = factors['stoch_k'].rolling(3).mean()

        # 6. 威廉姆斯指标
        factors['williams_r'] = -100 * (high_14 - data['close']) / (high_14 - low_14)

        # 7. 动量指标
        factors['momentum'] = data['close'] - data['close'].shift(10)

        # 8. 变化率指标
        factors['roc'] = (data['close'] - data['close'].shift(10)) / data['close'].shift(10) * 100

        # 9. 平均真实范围
        tr1 = data['high'] - data['low']
        tr2 = abs(data['high'] - data['close'].shift())
        tr3 = abs(data['low'] - data['close'].shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        factors['atr'] = tr.rolling(14).mean()

        # 10. 价格通道
        factors['price_channel'] = (data['close'] - data['low'].rolling(20).min()) / (data['high'].rolling(20).max() - data['low'].rolling(20).min())

        self.factor_categories['technical'] = list(factors.columns)

        return factors

    def _calculate_volatility_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算波动率类因子 (10个)"""
        factors = pd.DataFrame(index=data.index)

        # 1. 收益率波动率 (5分钟)
        factors['volatility_5min'] = data['close'].pct_change().rolling(5).std()

        # 2. 收益率波动率 (15分钟)
        factors['volatility_15min'] = data['close'].pct_change().rolling(15).std()

        # 3. Garman-Klass波动率估计
        log_hl = np.log(data['high'] / data['low'])
        log_co = np.log(data['close'] / data['open'])
        factors['garman_klass_vol'] = np.sqrt(0.5 * log_hl**2 - (2*np.log(2)-1) * log_co**2)

        # 4. Parkinson波动率估计
        factors['parkinson_vol'] = np.sqrt(0.361 * (log_hl**2))

        # 5. Rogers-Satchell波动率估计
        log_ho = np.log(data['high'] / data['open'])
        log_lo = np.log(data['low'] / data['open'])
        log_hc = np.log(data['high'] / data['close'])
        log_lc = np.log(data['low'] / data['close'])
        factors['rogers_satchell_vol'] = np.sqrt(log_ho * log_lo - log_hc * log_lc)

        # 6. Yang-Zhang波动率估计
        log_oc_prev = np.log(data['open'] / data['close'].shift())
        k = 0.34 / (1.34 + (20+1)/(20-1))
        factors['yang_zhang_vol'] = np.sqrt(
            log_oc_prev**2 +
            0.5 * log_hl**2 -
            (2*np.log(2)-1) * log_co**2 +
            2*k * (log_oc_prev**2 - log_co**2)
        )

        # 7. 已实现波动率 (1分钟)
        factors['realized_vol_1min'] = data['close'].pct_change().rolling(20).std()

        # 8. 波动率比率
        factors['volatility_ratio'] = factors['volatility_5min'] / factors['volatility_15min']

        # 9. 价格区间波动率
        factors['range_volatility'] = (data['high'] - data['low']) / data['close']

        # 10. 隐含波动率指标
        volume_ma_10 = data['volume'].rolling(10).mean()
        volume_relative_strength = data['volume'] / volume_ma_10
        factors['implied_vol_indicator'] = factors['volatility_5min'] * volume_relative_strength

        self.factor_categories['volatility'] = list(factors.columns)

        return factors

    def _calculate_advanced_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算100个高级因子"""
        factors = pd.DataFrame(index=data.index)

        # 高级波动率因子 (20个)
        volatility_factors = self._calculate_advanced_volatility_factors(data)
        factors = pd.concat([factors, volatility_factors], axis=1)

        # 市场微观结构因子 (40个)
        microstructure_factors = self._calculate_microstructure_factors(data)
        factors = pd.concat([factors, microstructure_factors], axis=1)

        # 高阶矩因子 (20个)
        moment_factors = self._calculate_high_order_moments(data)
        factors = pd.concat([factors, moment_factors], axis=1)

        # 流动性因子 (20个)
        liquidity_factors = self._calculate_liquidity_factors(data)
        factors = pd.concat([factors, liquidity_factors], axis=1)

        return factors

    def _calculate_advanced_volatility_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算高级波动率因子 (20个)"""
        factors = pd.DataFrame(index=data.index)

        returns = data['close'].pct_change()

        # 1. 不同窗口的波动率
        windows = [3, 5, 10, 20, 30, 60, 120, 240]
        for i, window in enumerate(windows):
            factors[f'advanced_vol_{window}'] = returns.rolling(window).std()

        # 2. 波动率的波动率
        factors['vol_of_vol'] = factors['advanced_vol_5'].rolling(20).std()

        # 3. 上行波动率
        positive_returns = returns.where(returns > 0, 0)
        factors['upward_volatility'] = positive_returns.rolling(10).std()

        # 4. 下行波动率
        negative_returns = returns.where(returns < 0, 0)
        factors['downward_volatility'] = negative_returns.rolling(10).std()

        # 5. 波动率偏度
        factors['volatility_skew'] = factors['upward_volatility'] / factors['downward_volatility']

        # 6. 已实现极差波动率
        factors['realized_range_vol'] = (data['high'] - data['low']) / data['close'].rolling(20).mean()

        # 7. 多尺度波动率
        factors['multiscale_vol'] = (
            factors['advanced_vol_3'] * 0.1 +
            factors['advanced_vol_10'] * 0.3 +
            factors['advanced_vol_30'] * 0.6
        )

        # 8. 波动率趋势
        factors['volatility_trend'] = factors['advanced_vol_10'] - factors['advanced_vol_30']

        # 9. 条件波动率
        high_vol_condition = factors['advanced_vol_10'] > factors['advanced_vol_10'].rolling(60).mean()
        factors['conditional_vol'] = returns.rolling(10).std().where(high_vol_condition, 0)

        # 10. 波动率持续性
        factors['volatility_persistence'] = factors['advanced_vol_10'].rolling(20).corr(factors['advanced_vol_10'].shift(1))

        # 11-20. 其他高级波动率指标
        factors['volatility_momentum'] = factors['advanced_vol_5'].pct_change(5)
        factors['volatility_mean_reversion'] = factors['advanced_vol_10'] - factors['advanced_vol_10'].rolling(60).mean()
        factors['overnight_volatility'] = abs(data['open'] - data['close'].shift()) / data['close'].shift()
        factors['intraday_volatility'] = (data['high'] - data['low']) / data['open']
        factors['volatility_efficiency'] = abs(data['close'] - data['open']) / (data['high'] - data['low'])
        factors['volatility_regime'] = (factors['advanced_vol_10'] > factors['advanced_vol_10'].rolling(240).mean()).astype(int)
        factors['volatility_concentration'] = factors['vol_of_vol'] / factors['advanced_vol_10']
        factors['garch_like_vol'] = returns.rolling(10).std() * np.sqrt(1 + 0.5 * (returns.rolling(10).std() / returns.rolling(60).std())**2)
        factors['volatility_asymmetry'] = (factors['upward_volatility'] - factors['downward_volatility']) / (factors['upward_volatility'] + factors['downward_volatility'])

        return factors

    def _calculate_microstructure_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算市场微观结构因子 (40个)"""
        factors = pd.DataFrame(index=data.index)

        returns = data['close'].pct_change()

        # Amihud非流动性指标及其变体 (10个)
        factors['amihud_illiquidity'] = abs(returns) / data['volume']
        factors['amihud_illiquidity_ma5'] = factors['amihud_illiquidity'].rolling(5).mean()
        factors['amihud_illiquidity_ma20'] = factors['amihud_illiquidity'].rolling(20).mean()
        factors['amihud_illiquidity_ratio'] = factors['amihud_illiquidity_ma5'] / factors['amihud_illiquidity_ma20']
        factors['amihud_illiquidity_trend'] = factors['amihud_illiquidity_ma5'].pct_change(5)
        factors['amihud_illiquidity_vol'] = factors['amihud_illiquidity'].rolling(10).std()
        factors['amihud_illiquidity_zscore'] = (factors['amihud_illiquidity'] - factors['amihud_illiquidity'].rolling(60).mean()) / factors['amihud_illiquidity'].rolling(60).std()
        factors['amihud_illiquidity_regime'] = (factors['amihud_illiquidity'] > factors['amihud_illiquidity'].rolling(240).mean()).astype(int)
        factors['log_amihud_illiquidity'] = np.log(factors['amihud_illiquidity'] + 1e-10)
        factors['amihud_illiquidity_momentum'] = factors['amihud_illiquidity_ma5'].pct_change(3)

        # Kyle's Lambda及其变体 (10个)
        price_change = data['close'] - data['open']
        volume_change = data['volume'] - data['volume'].shift()
        factors['kyle_lambda'] = abs(price_change) / data['volume']
        factors['kyle_lambda_ma5'] = factors['kyle_lambda'].rolling(5).mean()
        factors['kyle_lambda_ma20'] = factors['kyle_lambda'].rolling(20).mean()
        factors['kyle_lambda_ratio'] = factors['kyle_lambda_ma5'] / factors['kyle_lambda_ma20']
        factors['kyle_lambda_trend'] = factors['kyle_lambda_ma5'].pct_change(5)
        factors['kyle_lambda_vol'] = factors['kyle_lambda'].rolling(10).std()
        factors['kyle_lambda_zscore'] = (factors['kyle_lambda'] - factors['kyle_lambda'].rolling(60).mean()) / factors['kyle_lambda'].rolling(60).std()
        factors['kyle_lambda_correlation'] = factors['kyle_lambda'].rolling(10).corr(returns)
        factors['log_kyle_lambda'] = np.log(factors['kyle_lambda'] + 1e-10)
        factors['kyle_lambda_momentum'] = factors['kyle_lambda_ma5'].pct_change(3)

        # Roll spread及其变体 (10个)
        price_diff = data['close'].diff()
        factors['roll_spread'] = 2 * np.sqrt(-np.minimum(price_diff.rolling(2).cov(price_diff.shift(1)), 0))
        factors['roll_spread_ma5'] = factors['roll_spread'].rolling(5).mean()
        factors['roll_spread_ma20'] = factors['roll_spread'].rolling(20).mean()
        factors['roll_spread_ratio'] = factors['roll_spread_ma5'] / factors['roll_spread_ma20']
        factors['roll_spread_trend'] = factors['roll_spread_ma5'].pct_change(5)
        factors['roll_spread_vol'] = factors['roll_spread'].rolling(10).std()
        factors['roll_spread_zscore'] = (factors['roll_spread'] - factors['roll_spread'].rolling(60).mean()) / factors['roll_spread'].rolling(60).std()
        factors['roll_spread_correlation'] = factors['roll_spread'].rolling(10).corr(returns)
        factors['log_roll_spread'] = np.log(factors['roll_spread'] + 1e-10)
        factors['roll_spread_momentum'] = factors['roll_spread_ma5'].pct_change(3)

        # VPIN及其变体 (10个)
        volume_binned = data['volume'].rolling(20).sum()
        price_impact = abs(data['close'] - data['open']) / data['open']
        factors['vpin'] = volume_binned * price_impact
        factors['vpin_ma5'] = factors['vpin'].rolling(5).mean()
        factors['vpin_ma20'] = factors['vpin'].rolling(20).mean()
        factors['vpin_ratio'] = factors['vpin_ma5'] / factors['vpin_ma20']
        factors['vpin_trend'] = factors['vpin_ma5'].pct_change(5)
        factors['vpin_vol'] = factors['vpin'].rolling(10).std()
        factors['vpin_zscore'] = (factors['vpin'] - factors['vpin'].rolling(60).mean()) / factors['vpin'].rolling(60).std()
        factors['vpin_correlation'] = factors['vpin'].rolling(10).corr(returns)
        factors['log_vpin'] = np.log(factors['vpin'] + 1e-10)
        factors['vpin_momentum'] = factors['vpin_ma5'].pct_change(3)

        self.factor_categories['microstructure'] = list(factors.columns)

        return factors

    def _calculate_high_order_moments(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算高阶矩因子 (20个)"""
        factors = pd.DataFrame(index=data.index)

        returns = data['close'].pct_change()

        # 偏度指标 (10个)
        windows = [5, 10, 20, 30, 60]
        for window in windows:
            factors[f'skewness_{window}'] = returns.rolling(window).skew()
            factors[f'excess_kurtosis_{window}'] = returns.rolling(window).kurt()

        # Jarque-Bera正态性检验
        for window in [10, 20, 30]:
            n = window
            s = returns.rolling(window).skew()
            k = returns.rolling(window).kurt()
            factors[f'jarque_bera_{window}'] = (n/6) * (s**2 + 0.25*(k-3)**2)

        # 高阶矩相关因子
        factors['skewness_trend'] = factors['skewness_10'] - factors['skewness_30']
        factors['kurtosis_trend'] = factors['excess_kurtosis_10'] - factors['excess_kurtosis_30']
        factors['skew_kurt_ratio'] = factors['skewness_10'] / (factors['excess_kurtosis_10'] + 1e-10)
        factors['momentum_skew_interaction'] = returns.rolling(5).mean() * factors['skewness_10']
        factors['volatility_skew_interaction'] = returns.rolling(10).std() * factors['skewness_10']

        return factors

    def _calculate_liquidity_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算流动性因子 (20个)"""
        factors = pd.DataFrame(index=data.index)

        returns = data['close'].pct_change()

        # 流动性比率
        factors['turnover_rate'] = data['volume'] / data['volume'].rolling(20).mean()
        factors['turnover_rate_ma5'] = factors['turnover_rate'].rolling(5).mean()
        factors['turnover_rate_ma20'] = factors['turnover_rate'].rolling(20).mean()
        factors['turnover_rate_ratio'] = factors['turnover_rate_ma5'] / factors['turnover_rate_ma20']
        factors['turnover_rate_trend'] = factors['turnover_rate_ma5'].pct_change(5)

        # 买卖价差估计
        factors['effective_spread'] = abs(data['high'] - data['low']) / data['close']
        factors['effective_spread_ma5'] = factors['effective_spread'].rolling(5).mean()
        factors['effective_spread_ma20'] = factors['effective_spread'].rolling(20).mean()
        factors['effective_spread_ratio'] = factors['effective_spread_ma5'] / factors['effective_spread_ma20']
        factors['effective_spread_trend'] = factors['effective_spread_ma5'].pct_change(5)

        # 流动性综合指标
        factors['liquidity_score'] = data['volume'] / factors['effective_spread']
        factors['liquidity_score_ma5'] = factors['liquidity_score'].rolling(5).mean()
        factors['liquidity_score_ma20'] = factors['liquidity_score'].rolling(20).mean()
        factors['liquidity_score_ratio'] = factors['liquidity_score_ma5'] / factors['liquidity_score_ma20']
        factors['liquidity_score_trend'] = factors['liquidity_score_ma5'].pct_change(5)

        # 市场深度指标
        factors['market_depth'] = data['volume'] * data['close']
        factors['market_depth_ma5'] = factors['market_depth'].rolling(5).mean()
        factors['market_depth_ma20'] = factors['market_depth'].rolling(20).mean()
        factors['market_depth_ratio'] = factors['market_depth_ma5'] / factors['market_depth_ma20']
        factors['market_depth_trend'] = factors['market_depth_ma5'].pct_change(5)

        return factors

    def get_factor_summary(self) -> Dict:
        """获取因子摘要信息"""
        total_factors = sum(len(factors) for factors in self.factor_categories.values())

        summary = {
            'total_factors': total_factors,
            'categories': {}
        }

        for category, factors in self.factor_categories.items():
            summary['categories'][category] = {
                'count': len(factors),
                'factors': factors
            }

        return summary