#!/usr/bin/env python3
"""
测试高频因子分析系统
验证150个因子的计算功能
"""

import os
import sys
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def test_factor_calculator():
    """测试因子计算器"""
    print("🧪 测试因子计算器...")

    from src.factors.factor_calculator import HighFrequencyFactorCalculator

    # 生成示例数据
    np.random.seed(42)
    n_minutes = 1440  # 1天的分钟数
    date_range = pd.date_range(start='2024-01-01', periods=n_minutes, freq='1T')

    # 生成OHLCV数据
    base_price = 60000
    returns = np.random.normal(0, 0.001, n_minutes)
    prices = base_price * np.cumprod(1 + returns)

    data = pd.DataFrame({
        'open': prices,
        'high': prices * (1 + np.abs(np.random.normal(0, 0.0005, n_minutes))),
        'low': prices * (1 - np.abs(np.random.normal(0, 0.0005, n_minutes))),
        'close': prices,
        'volume': np.random.lognormal(10, 0.5, n_minutes)
    }, index=date_range)

    print(f"✅ 生成测试数据: {len(data)} 条记录")

    # 创建因子计算器
    calculator = HighFrequencyFactorCalculator()

    # 计算因子
    print("🔬 计算150个高频因子...")
    factors = calculator.calculate_all_factors(data)

    print(f"✅ 计算完成，共 {len(factors.columns)} 个因子")

    # 检查因子分类
    summary = calculator.get_factor_summary()
    print("\n📊 因子分类摘要:")
    for category, info in summary['categories'].items():
        print(f"  - {category}: {info['count']} 个因子")

    # 计算IC值
    data['returns'] = data['close'].pct_change()
    combined_data = pd.concat([data, factors], axis=1)

    print("\n📈 计算IC值...")
    ic_results = []
    for factor_name in factors.columns:
        valid_data = combined_data[[factor_name, 'returns']].dropna()
        if len(valid_data) > 30:
            ic = valid_data[factor_name].corr(valid_data['returns'])
            if not np.isnan(ic):
                ic_results.append({
                    'factor': factor_name,
                    'ic': ic,
                    'abs_ic': abs(ic)
                })

    ic_df = pd.DataFrame(ic_results)
    ic_df = ic_df.sort_values('abs_ic', ascending=False)

    print(f"\n🏆 Top 10 IC因子:")
    for i, row in ic_df.head(10).iterrows():
        print(f"  {i+1}. {row['factor']}: {row['ic']:.4f}")

    print(f"\n📋 IC统计:")
    print(f"  平均IC: {ic_df['ic'].mean():.4f}")
    print(f"  IC标准差: {ic_df['ic'].std():.4f}")
    print(f"  正IC因子比例: {(ic_df['ic'] > 0).mean():.1%}")

    return True

def test_data_preprocessor():
    """测试数据预处理器"""
    print("\n🧪 测试数据预处理器...")

    from src.utils.data_preprocessor import DataPreprocessor

    # 生成有问题的测试数据
    np.random.seed(42)
    n_minutes = 1000
    date_range = pd.date_range(start='2024-01-01', periods=n_minutes, freq='1T')

    data = pd.DataFrame({
        'open': np.random.uniform(59000, 61000, n_minutes),
        'high': np.random.uniform(59000, 61000, n_minutes),
        'low': np.random.uniform(59000, 61000, n_minutes),
        'close': np.random.uniform(59000, 61000, n_minutes),
        'volume': np.random.uniform(1000000, 2000000, n_minutes)
    }, index=date_range)

    # 添加一些缺失值和异常值
    data.loc[data.index[10:15], 'close'] = np.nan
    data.loc[data.index[20:25], 'volume'] = -100  # 异常值

    preprocessor = DataPreprocessor()

    # 验证数据
    validation = preprocessor.validate_data(data)
    print(f"  数据验证: {'通过' if validation['is_valid'] else '失败'}")
    if validation['warnings']:
        print(f"  警告: {len(validation['warnings'])} 个")

    # 清洗数据
    clean_data = preprocessor.clean_data(data)
    print(f"✅ 数据清洗完成: {len(data)} -> {len(clean_data)} 条记录")

    # 添加基础特征
    enhanced_data = preprocessor.add_basic_features(clean_data)
    print(f"✅ 特征增强完成: {len(clean_data)} -> {len(enhanced_data.columns)} 列")

    return True

def test_visualization():
    """测试可视化模块"""
    print("\n🧪 测试可视化模块...")

    try:
        from src.utils.visualization import FactorVisualizer

        visualizer = FactorVisualizer()
        print("✅ 可视化模块初始化成功")

        # 生成简单的测试数据
        factor_names = [f'factor_{i}' for i in range(20)]
        ic_values = np.random.normal(0, 0.05, 20)
        ic_data = pd.Series(ic_values, index=factor_names)

        print("✅ 测试数据生成成功")

        return True

    except Exception as e:
        print(f"❌ 可视化模块测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("🧪 高频因子分析系统测试")
    print("=" * 60)

    success_count = 0
    total_tests = 3

    # 运行测试
    try:
        if test_factor_calculator():
            success_count += 1
    except Exception as e:
        print(f"❌ 因子计算器测试失败: {e}")

    try:
        if test_data_preprocessor():
            success_count += 1
    except Exception as e:
        print(f"❌ 数据预处理器测试失败: {e}")

    try:
        if test_visualization():
            success_count += 1
    except Exception as e:
        print(f"❌ 可视化模块测试失败: {e}")

    # 测试结果
    print("\n" + "=" * 60)
    print(f"🎯 测试结果: {success_count}/{total_tests} 通过")

    if success_count == total_tests:
        print("🎉 所有测试通过！系统运行正常")
    else:
        print("⚠️ 部分测试失败，请检查相关模块")

    print("=" * 60)

if __name__ == "__main__":
    main()