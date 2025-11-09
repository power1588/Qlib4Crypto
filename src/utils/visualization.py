"""
可视化工具
支持中文显示和专业的金融图表
"""

import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import seaborn as sns
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

class FactorVisualizer:
    """因子可视化器"""

    def __init__(self):
        self.setup_chinese_font()
        self.setup_style()

    def setup_chinese_font(self):
        """设置中文字体"""
        try:
            # 查找系统中的中文字体
            chinese_fonts = []
            for font in fm.fontManager.ttflist:
                if any(name in font.name for name in ['SimHei', 'SimSun', 'Microsoft YaHei', 'Heiti', 'KaiTi', 'FangSong', 'STHeiti']):
                    chinese_fonts.append(font.name)

            if chinese_fonts:
                plt.rcParams['font.sans-serif'] = [chinese_fonts[0], 'Arial Unicode MS']
                print(f"✅ 使用中文字体: {chinese_fonts[0]}")
            else:
                plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
                print("⚠️ 未找到系统中文字体，使用备用字体")

            plt.rcParams['axes.unicode_minus'] = False
            return True

        except Exception as e:
            plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei']
            plt.rcParams['axes.unicode_minus'] = False
            print(f"⚠️ 字体设置失败: {e}")
            return False

    def setup_style(self):
        """设置图表样式"""
        plt.style.use('default')
        sns.set_palette("husl")

        # 设置图表参数
        plt.rcParams['figure.figsize'] = (12, 8)
        plt.rcParams['figure.dpi'] = 300
        plt.rcParams['savefig.dpi'] = 300
        plt.rcParams['savefig.bbox'] = 'tight'
        plt.rcParams['savefig.pad_inches'] = 0.1

    def plot_ic_ranking(self, ic_data: pd.DataFrame, symbol: str,
                       top_n: int = 20, save_path: Optional[str] = None) -> None:
        """
        绘制IC值排序图

        Parameters:
        -----------
        ic_data : pd.DataFrame
            IC数据
        symbol : str
            交易对符号
        top_n : int
            显示前N个因子
        save_path : str, optional
            保存路径
        """
        # 计算IC统计
        ic_mean = ic_data.mean()
        ic_std = ic_data.std()
        ic_ir = ic_mean / ic_std

        # 按IC绝对值排序
        ic_abs = ic_mean.abs()
        top_factors = ic_abs.sort_values(ascending=False).head(top_n)

        # 准备数据
        factors = top_factors.index
        ic_values = ic_mean.loc[factors]
        ic_colors = ['green' if x > 0 else 'red' for x in ic_values]

        # 创建图表
        fig, ax = plt.subplots(figsize=(14, 10))

        # 绘制柱状图
        bars = ax.barh(range(len(factors)), ic_values, color=ic_colors, alpha=0.7)

        # 添加数值标签
        for i, (bar, value) in enumerate(zip(bars, ic_values)):
            ax.text(value + 0.001 if value > 0 else value - 0.001, i,
                   f'{value:.4f}', ha='left' if value > 0 else 'right',
                   va='center', fontsize=10, fontweight='bold')

        # 设置图表属性
        ax.set_yticks(range(len(factors)))
        ax.set_yticklabels(factors, fontsize=11)
        ax.set_xlabel('IC值', fontsize=14, fontweight='bold')
        ax.set_title(f'{symbol} 高频因子IC排序 (Top {top_n})', fontsize=16, fontweight='bold')
        ax.grid(True, alpha=0.3)

        # 添加零线
        ax.axvline(x=0, color='black', linestyle='-', alpha=0.5)

        # 调整布局
        plt.tight_layout()

        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✅ IC排序图已保存至: {save_path}")

        plt.show()

    def plot_factor_category_performance(self, factor_data: pd.DataFrame,
                                       factor_categories: Dict,
                                       symbol: str,
                                       save_path: Optional[str] = None) -> None:
        """
        绘制因子类别表现对比

        Parameters:
        -----------
        factor_data : pd.DataFrame
            因子数据
        factor_categories : Dict
            因子分类
        symbol : str
            交易对符号
        save_path : str, optional
            保存路径
        """
        # 计算每个类别的平均IC
        category_performance = {}
        for category, factors in factor_categories.items():
            valid_factors = [f for f in factors if f in factor_data.columns]
            if valid_factors:
                category_ic = factor_data[valid_factors].mean()
                category_performance[category] = category_ic.mean()

        # 准备数据
        categories = list(category_performance.keys())
        values = list(category_performance.values())
        colors = plt.cm.Set3(np.linspace(0, 1, len(categories)))

        # 创建图表
        fig, ax = plt.subplots(figsize=(12, 8))

        # 绘制柱状图
        bars = ax.bar(categories, values, color=colors, alpha=0.8)

        # 添加数值标签
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.001,
                   f'{value:.4f}', ha='center', va='bottom', fontsize=12, fontweight='bold')

        # 设置图表属性
        ax.set_xlabel('因子类别', fontsize=14, fontweight='bold')
        ax.set_ylabel('平均IC值', fontsize=14, fontweight='bold')
        ax.set_title(f'{symbol} 各类别因子表现对比', fontsize=16, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')

        # 旋转x轴标签
        plt.xticks(rotation=45, ha='right')

        # 添加零线
        ax.axhline(y=0, color='black', linestyle='-', alpha=0.5)

        # 调整布局
        plt.tight_layout()

        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✅ 因子类别表现图已保存至: {save_path}")

        plt.show()

    def plot_ic_distribution(self, ic_data: pd.DataFrame, symbol: str,
                           save_path: Optional[str] = None) -> None:
        """
        绘制IC分布分析

        Parameters:
        -----------
        ic_data : pd.DataFrame
            IC数据
        symbol : str
            交易对符号
        save_path : str, optional
            保存路径
        """
        # 计算IC统计
        ic_mean = ic_data.mean()
        ic_std = ic_data.std()
        ic_ir = ic_mean / ic_std

        # 创建2x2子图
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle(f'{symbol} IC分布分析', fontsize=18, fontweight='bold')

        # 1. IC值分布直方图
        ax1 = axes[0, 0]
        ax1.hist(ic_mean, bins=20, alpha=0.7, color='skyblue', edgecolor='black')
        ax1.axvline(ic_mean.mean(), color='red', linestyle='--', linewidth=2, label=f'均值: {ic_mean.mean():.4f}')
        ax1.set_xlabel('IC值', fontsize=12)
        ax1.set_ylabel('频数', fontsize=12)
        ax1.set_title('IC值分布', fontsize=14, fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # 2. |IC|值分布直方图
        ax2 = axes[0, 1]
        ic_abs = ic_mean.abs()
        ax2.hist(ic_abs, bins=20, alpha=0.7, color='lightgreen', edgecolor='black')
        ax2.axvline(ic_abs.mean(), color='red', linestyle='--', linewidth=2, label=f'均值: {ic_abs.mean():.4f}')
        ax2.set_xlabel('|IC|值', fontsize=12)
        ax2.set_ylabel('频数', fontsize=12)
        ax2.set_title('|IC|值分布', fontsize=14, fontweight='bold')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        # 3. IC累积分布
        ax3 = axes[1, 0]
        sorted_ic = np.sort(ic_mean)
        cumulative = np.arange(1, len(sorted_ic) + 1) / len(sorted_ic)
        ax3.plot(sorted_ic, cumulative, linewidth=2, color='purple')
        ax3.axvline(0, color='red', linestyle='--', alpha=0.7)
        ax3.axhline(0.5, color='red', linestyle='--', alpha=0.7)
        ax3.set_xlabel('IC值', fontsize=12)
        ax3.set_ylabel('累积概率', fontsize=12)
        ax3.set_title('IC累积分布', fontsize=14, fontweight='bold')
        ax3.grid(True, alpha=0.3)

        # 4. 正负IC比例饼图
        ax4 = axes[1, 1]
        positive_ic = (ic_mean > 0).sum()
        negative_ic = (ic_mean < 0).sum()
        zero_ic = (ic_mean == 0).sum()

        if zero_ic > 0:
            sizes = [positive_ic, negative_ic, zero_ic]
            labels = [f'正IC: {positive_ic}', f'负IC: {negative_ic}', f'零IC: {zero_ic}']
            colors = ['green', 'red', 'gray']
        else:
            sizes = [positive_ic, negative_ic]
            labels = [f'正IC: {positive_ic}', f'负IC: {negative_ic}']
            colors = ['green', 'red']

        ax4.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
        ax4.set_title('正负IC比例', fontsize=14, fontweight='bold')

        # 调整布局
        plt.tight_layout()

        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✅ IC分布分析图已保存至: {save_path}")

        plt.show()

    def plot_factor_correlation_heatmap(self, factor_data: pd.DataFrame,
                                     symbol: str,
                                     top_n: int = 30,
                                     save_path: Optional[str] = None) -> None:
        """
        绘制因子相关性热力图

        Parameters:
        -----------
        factor_data : pd.DataFrame
            因子数据
        symbol : str
            交易对符号
        top_n : int
            显示前N个因子
        save_path : str, optional
            保存路径
        """
        # 选择前N个因子
        factor_cols = factor_data.columns[:top_n]
        correlation_matrix = factor_data[factor_cols].corr()

        # 创建图表
        plt.figure(figsize=(16, 14))

        # 绘制热力图
        mask = np.triu(np.ones_like(correlation_matrix, dtype=bool))
        sns.heatmap(correlation_matrix, mask=mask, annot=False, cmap='RdBu_r',
                   center=0, square=True, linewidths=0.5, cbar_kws={"shrink": 0.8})

        plt.title(f'{symbol} 前{top_n}个因子相关性热力图', fontsize=16, fontweight='bold')
        plt.xticks(rotation=45, ha='right')
        plt.yticks(rotation=0)
        plt.tight_layout()

        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✅ 因子相关性热力图已保存至: {save_path}")

        plt.show()

    def plot_model_comparison(self, model_results: Dict, save_path: Optional[str] = None) -> None:
        """
        绘制模型对比图

        Parameters:
        -----------
        model_results : Dict
            模型结果字典
        save_path : str, optional
            保存路径
        """
        models = list(model_results.keys())
        metrics = ['IC', 'IR', 'RankIC', 'RankIR']

        # 准备数据
        comparison_data = {}
        for model in models:
            comparison_data[model] = {metric: model_results[model].get(metric, 0) for metric in metrics}

        df_comparison = pd.DataFrame(comparison_data).T

        # 创建图表
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('模型性能对比', fontsize=18, fontweight='bold')

        # 为每个指标创建子图
        for i, metric in enumerate(metrics):
            ax = axes[i // 2, i % 2]
            values = df_comparison[metric]
            colors = plt.cm.Set2(np.linspace(0, 1, len(models)))

            bars = ax.bar(models, values, color=colors, alpha=0.8)

            # 添加数值标签
            for bar, value in zip(bars, values):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + values.max() * 0.01,
                       f'{value:.4f}', ha='center', va='bottom', fontsize=12, fontweight='bold')

            ax.set_title(f'{metric}对比', fontsize=14, fontweight='bold')
            ax.set_ylabel(metric, fontsize=12)
            ax.grid(True, alpha=0.3, axis='y')

            # 旋转x轴标签
            ax.tick_params(axis='x', rotation=45)

        plt.tight_layout()

        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✅ 模型对比图已保存至: {save_path}")

        plt.show()

    def create_comprehensive_dashboard(self, factor_data: pd.DataFrame,
                                     ic_data: pd.DataFrame,
                                     factor_categories: Dict,
                                     symbol: str,
                                     save_path: Optional[str] = None) -> None:
        """
        创建综合分析仪表板

        Parameters:
        -----------
        factor_data : pd.DataFrame
            因子数据
        ic_data : pd.DataFrame
            IC数据
        factor_categories : Dict
            因子分类
        symbol : str
            交易对符号
        save_path : str, optional
            保存路径
        """
        # 创建4个子图的大图
        fig = plt.figure(figsize=(20, 16))
        fig.suptitle(f'{symbol} 高频因子综合分析仪表板', fontsize=20, fontweight='bold')

        # 1. Top 20 IC排序
        ax1 = plt.subplot(2, 2, 1)
        ic_mean = ic_data.mean()
        ic_abs = ic_mean.abs()
        top_20_factors = ic_abs.sort_values(ascending=False).head(20)
        top_20_values = ic_mean.loc[top_20_factors.index]
        colors = ['green' if x > 0 else 'red' for x in top_20_values]

        bars = ax1.barh(range(len(top_20_factors)), top_20_values, color=colors, alpha=0.7)
        ax1.set_yticks(range(len(top_20_factors)))
        ax1.set_yticklabels(top_20_factors.index, fontsize=10)
        ax1.set_xlabel('IC值', fontsize=12)
        ax1.set_title('Top 20 IC因子', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.axvline(x=0, color='black', linestyle='-', alpha=0.5)

        # 2. 因子类别表现
        ax2 = plt.subplot(2, 2, 2)
        category_performance = {}
        for category, factors in factor_categories.items():
            valid_factors = [f for f in factors if f in factor_data.columns]
            if valid_factors:
                category_ic = ic_data[valid_factors].mean()
                category_performance[category] = category_ic.mean()

        categories = list(category_performance.keys())
        values = list(category_performance.values())
        colors = plt.cm.Set3(np.linspace(0, 1, len(categories)))

        bars = ax2.bar(categories, values, color=colors, alpha=0.8)
        ax2.set_xlabel('因子类别', fontsize=12)
        ax2.set_ylabel('平均IC值', fontsize=12)
        ax2.set_title('各类别因子表现', fontsize=14, fontweight='bold')
        ax2.grid(True, alpha=0.3, axis='y')
        plt.xticks(rotation=45, ha='right')
        ax2.axhline(y=0, color='black', linestyle='-', alpha=0.5)

        # 3. IC分布
        ax3 = plt.subplot(2, 2, 3)
        ax3.hist(ic_mean, bins=15, alpha=0.7, color='skyblue', edgecolor='black')
        ax3.axvline(ic_mean.mean(), color='red', linestyle='--', linewidth=2, label=f'均值: {ic_mean.mean():.4f}')
        ax3.set_xlabel('IC值', fontsize=12)
        ax3.set_ylabel('频数', fontsize=12)
        ax3.set_title('IC值分布', fontsize=14, fontweight='bold')
        ax3.legend()
        ax3.grid(True, alpha=0.3)

        # 4. 因子统计摘要
        ax4 = plt.subplot(2, 2, 4)
        ax4.axis('off')

        # 计算统计信息
        total_factors = len(ic_mean)
        positive_factors = (ic_mean > 0).sum()
        negative_factors = (ic_mean < 0).sum()
        mean_ic = ic_mean.mean()
        std_ic = ic_mean.std()
        max_ic = ic_mean.max()
        min_ic = ic_mean.min()

        stats_text = f"""
        统计摘要
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        总因子数量: {total_factors}
        正IC因子: {positive_factors} ({positive_factors/total_factors*100:.1f}%)
        负IC因子: {negative_factors} ({negative_factors/total_factors*100:.1f}%)

        IC均值: {mean_ic:.4f}
        IC标准差: {std_ic:.4f}
        IC最大值: {max_ic:.4f}
        IC最小值: {min_ic:.4f}

        最佳因子: {ic_mean.idxmax()} ({max_ic:.4f})
        最差因子: {ic_mean.idxmin()} ({min_ic:.4f})
        """

        ax4.text(0.1, 0.9, stats_text, transform=ax4.transAxes, fontsize=14,
                verticalalignment='top', fontfamily='monospace',
                bbox=dict(boxstyle='round', facecolor='lightgray', alpha=0.8))

        plt.tight_layout()

        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✅ 综合分析仪表板已保存至: {save_path}")

        plt.show()