#!/usr/bin/env python3
"""
高频因子分析主程序
150个1分钟高频因子计算、模型训练和对比分析
"""

import os
import sys
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from factors.factor_calculator import HighFrequencyFactorCalculator
from utils.data_preprocessor import DataPreprocessor
from utils.visualization import FactorVisualizer
from models.model_trainer import ModelTrainer

def load_sample_data():
    """加载示例数据"""
    print("🔄 加载示例数据...")

    # 检查data目录中是否有真实数据
    data_dir = "data/binance/spot"
    symbols = ['BTCUSDT', 'ETHUSDT']

    all_data = {}
    preprocessor = DataPreprocessor()

    for symbol in symbols:
        symbol_dir = os.path.join(data_dir, symbol)
        if os.path.exists(symbol_dir):
            try:
                # 加载真实数据
                data = preprocessor.load_data_from_directory(data_dir, symbol)
                print(f"✅ 成功加载 {symbol} 真实数据: {len(data)} 条记录")
            except Exception as e:
                print(f"⚠️ 加载 {symbol} 真实数据失败: {e}")
                # 生成示例数据
                data = generate_sample_data(symbol)
                print(f"✅ 生成 {symbol} 示例数据: {len(data)} 条记录")
        else:
            # 生成示例数据
            data = generate_sample_data(symbol)
            print(f"✅ 生成 {symbol} 示例数据: {len(data)} 条记录")

        # 数据预处理
        validation_result = preprocessor.validate_data(data)
        if validation_result['warnings']:
            print(f"⚠️ {symbol} 数据验证警告: {validation_result['warnings']}")

        clean_data = preprocessor.clean_data(data)
        enhanced_data = preprocessor.add_basic_features(clean_data)

        all_data[symbol] = enhanced_data

    return all_data

def generate_sample_data(symbol: str, days: int = 30) -> pd.DataFrame:
    """生成示例数据"""
    # 生成时间索引（1分钟频率）
    end_date = pd.Timestamp.now().floor('T')
    start_date = end_date - pd.Timedelta(days=days)
    date_range = pd.date_range(start=start_date, end=end_date, freq='1T')

    # 生成基础价格数据（模拟随机游走）
    np.random.seed(42 if symbol == 'BTCUSDT' else 123)
    n_minutes = len(date_range)

    # 模拟价格
    if symbol == 'BTCUSDT':
        base_price = 60000
        volatility = 0.02
    else:  # ETHUSDT
        base_price = 3000
        volatility = 0.025

    # 生成收益率
    returns = np.random.normal(0, volatility / np.sqrt(1440), n_minutes)  # 日化波动率转换为分钟

    # 生成价格序列
    log_prices = np.log(base_price) + np.cumsum(returns)
    prices = np.exp(log_prices)

    # 生成OHLC数据
    noise_factor = 0.001
    high = prices * (1 + np.abs(np.random.normal(0, noise_factor, n_minutes)))
    low = prices * (1 - np.abs(np.random.normal(0, noise_factor, n_minutes)))
    open_price = np.roll(prices, 1)
    open_price[0] = prices[0]

    # 确保OHLC逻辑
    high = np.maximum(high, np.maximum(open_price, prices))
    low = np.minimum(low, np.minimum(open_price, prices))

    # 生成成交量
    base_volume = 1000000 if symbol == 'BTCUSDT' else 500000
    volume = np.random.lognormal(
        np.log(base_volume), 0.5, n_minutes
    ) * (1 + np.abs(returns) * 10)  # 成交量与价格波动相关

    # 创建DataFrame
    data = pd.DataFrame({
        'open': open_price,
        'high': high,
        'low': low,
        'close': prices,
        'volume': volume
    }, index=date_range)

    # 移除周末数据（简化处理）
    data = data[data.index.dayofweek < 5]

    return data

def analyze_factors(data_dict: Dict[str, pd.DataFrame]) -> Dict[str, Dict]:
    """分析因子"""
    print("\n🔬 开始因子分析...")

    calculator = HighFrequencyFactorCalculator()
    results = {}

    for symbol, data in data_dict.items():
        print(f"\n处理 {symbol}...")

        # 计算因子
        factors = calculator.calculate_all_factors(data)
        print(f"✅ 计算了 {len(factors.columns)} 个因子")

        # 合并因子和原始数据
        combined_data = pd.concat([data, factors], axis=1)

        # 计算IC值
        ic_data = pd.DataFrame(index=factors.columns)
        for factor_name in factors.columns:
            # 移除NaN值
            valid_data = combined_data[[factor_name, 'returns']].dropna()
            if len(valid_data) > 30:  # 至少需要30个观测值
                ic = valid_data[factor_name].corr(valid_data['returns'])
                ic_data.loc[factor_name, 'IC'] = ic

        results[symbol] = {
            'data': combined_data,
            'factors': factors,
            'ic_data': ic_data,
            'factor_categories': calculator.factor_categories
        }

        print(f"✅ {symbol} 因子分析完成")

    return results

def train_models(factor_results: Dict[str, Dict]) -> Dict[str, ModelTrainer]:
    """训练模型"""
    print("\n🤖 开始模型训练...")

    model_results = {}

    for symbol, results in factor_results.items():
        print(f"\n训练 {symbol} 模型...")

        trainer = ModelTrainer()

        # 准备数据
        data = trainer.prepare_data(results['data'])

        # 训练OLS模型
        print("  训练OLS线性模型...")
        ols_results = trainer.train_ols_model(data, model_type='linear')

        print("  训练Ridge模型...")
        ridge_results = trainer.train_ols_model(data, model_type='ridge')

        # 训练XGBoost模型
        print("  训练XGBoost模型...")
        xgb_results = trainer.train_xgboost_model(data)

        # 训练随机森林模型
        print("  训练随机森林模型...")
        rf_results = trainer.train_random_forest_model(data)

        model_results[symbol] = trainer

        # 显示模型对比
        comparison = trainer.compare_models()
        print(f"\n{symbol} 模型性能对比:")
        print(comparison.round(4))

    return model_results

def create_visualizations(factor_results: Dict[str, Dict], model_results: Dict[str, ModelTrainer]):
    """创建可视化"""
    print("\n📊 创建可视化图表...")

    visualizer = FactorVisualizer()

    # 创建输出目录
    os.makedirs('analysis_results', exist_ok=True)

    for symbol, results in factor_results.items():
        print(f"\n生成 {symbol} 可视化...")

        symbol_dir = f'analysis_results/{symbol}'
        os.makedirs(symbol_dir, exist_ok=True)

        # IC排序图
        visualizer.plot_ic_ranking(
            results['ic_data'], symbol,
            save_path=f'{symbol_dir}/ic_ranking.png'
        )

        # 因子类别表现
        visualizer.plot_factor_category_performance(
            results['data'], results['factor_categories'], symbol,
            save_path=f'{symbol_dir}/category_performance.png'
        )

        # IC分布
        visualizer.plot_ic_distribution(
            results['ic_data'], symbol,
            save_path=f'{symbol_dir}/ic_distribution.png'
        )

        # 因子相关性热力图
        visualizer.plot_factor_correlation_heatmap(
            results['factors'], symbol, top_n=30,
            save_path=f'{symbol_dir}/correlation_heatmap.png'
        )

    # 模型对比图
    if len(model_results) > 0:
        first_symbol = list(model_results.keys())[0]
        trainer = model_results[first_symbol]
        comparison_results = {}

        for model_name, result in trainer.model_results.items():
            comparison_results[model_name] = result['ic_metrics']

        visualizer.plot_model_comparison(
            comparison_results,
            save_path='analysis_results/model_comparison.png'
        )

    print("✅ 可视化图表生成完成")

def generate_report(factor_results: Dict[str, Dict], model_results: Dict[str, ModelTrainer]):
    """生成分析报告"""
    print("\n📄 生成分析报告...")

    report = []
    report.append("# 高频因子分析报告")
    report.append("=" * 50)
    report.append("")

    # 因子分析摘要
    report.append("## 因子分析摘要")
    report.append("")
    for symbol, results in factor_results.items():
        report.append(f"### {symbol}")
        report.append(f"- 总因子数量: {len(results['factors'].columns)}")

        # IC统计
        ic_data = results['ic_data'].dropna()
        if not ic_data.empty:
            mean_ic = ic_data['IC'].mean()
            std_ic = ic_data['IC'].std()
            positive_ic = (ic_data['IC'] > 0).sum()
            total_factors = len(ic_data)

            report.append(f"- 平均IC: {mean_ic:.4f}")
            report.append(f"- IC标准差: {std_ic:.4f}")
            report.append(f"- 正IC因子比例: {positive_ic/total_factors*100:.1f}%")

            # 最佳和最差因子
            best_factor = ic_data['IC'].idxmax()
            worst_factor = ic_data['IC'].idxmin()
            report.append(f"- 最佳因子: {best_factor} ({ic_data.loc[best_factor, 'IC']:.4f})")
            report.append(f"- 最差因子: {worst_factor} ({ic_data.loc[worst_factor, 'IC']:.4f})")

        report.append("")

    # 模型性能摘要
    report.append("## 模型性能摘要")
    report.append("")
    for symbol, trainer in model_results.items():
        report.append(f"### {symbol}")
        comparison = trainer.compare_models()
        report.append(comparison.round(4).to_string())
        report.append("")

    # 保存报告
    report_text = '\n'.join(report)
    with open('analysis_results/factor_analysis_report.md', 'w', encoding='utf-8') as f:
        f.write(report_text)

    print("✅ 分析报告已保存至: analysis_results/factor_analysis_report.md")

def main():
    """主函数"""
    print("=" * 60)
    print("🚀 高频因子分析系统")
    print("150个1分钟高频因子 + 模型对比分析")
    print("=" * 60)

    try:
        # 1. 加载数据
        data_dict = load_sample_data()

        # 2. 因子分析
        factor_results = analyze_factors(data_dict)

        # 3. 模型训练
        model_results = train_models(factor_results)

        # 4. 创建可视化
        create_visualizations(factor_results, model_results)

        # 5. 生成报告
        generate_report(factor_results, model_results)

        print("\n🎉 分析完成！")
        print("=" * 60)
        print("结果保存在 analysis_results/ 目录中:")
        print("- IC排序图: {symbol}/ic_ranking.png")
        print("- 因子类别表现: {symbol}/category_performance.png")
        print("- IC分布: {symbol}/ic_distribution.png")
        print("- 相关性热力图: {symbol}/correlation_heatmap.png")
        print("- 模型对比: model_comparison.png")
        print("- 分析报告: factor_analysis_report.md")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 分析过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()