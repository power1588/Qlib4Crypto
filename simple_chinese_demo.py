#!/usr/bin/env python3
"""
简单的中文图表演示 - 确保中文能正确显示
"""

import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np
import os

def setup_chinese_font():
    """设置中文字体"""
    try:
        # 尝试使用系统中的中文字体
        chinese_fonts = []
        for font in fm.fontManager.ttflist:
            if any(name in font.name for name in ['SimHei', 'SimSun', 'Microsoft YaHei', 'Heiti', 'KaiTi', 'FangSong', 'STHeiti']):
                chinese_fonts.append(font.name)

        if chinese_fonts:
            plt.rcParams['font.sans-serif'] = [chinese_fonts[0], 'Arial Unicode MS']
            print(f"✅ 使用中文字体: {chinese_fonts[0]}")
            return True

        # 设置默认字体
        plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
        print("⚠️ 使用默认字体设置")
        return False

    except Exception as e:
        print(f"❌ 中文字体设置失败: {e}")
        plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei']
        return False

# 设置字体
setup_chinese_font()
plt.rcParams['axes.unicode_minus'] = False

def create_simple_charts():
    """创建简单的中文图表演示"""
    print("🚀 创建中文图表演示...")

    # 创建输出目录
    os.makedirs('chinese_demo_results', exist_ok=True)

    # 模拟因子数据
    factors = [
        'AMIHUD_15MIN',
        'GK_VOL_5MIN',
        'PARKINSON_VOL_5MIN',
        'ROLL_SPREAD_10MIN',
        'VPIN_15MIN',
        'VOL_RATIO_15MIN',
        'HL_SPREAD_10MIN',
        'PRICE_VOL_CORR_5MIN',
        'RSI',
        'BB_POSITION'
    ]

    # 生成模拟IC值
    np.random.seed(42)
    btc_ics = np.random.normal(0.01, 0.008, len(factors))
    eth_ics = np.random.normal(0.015, 0.012, len(factors))

    # 图表1: BTC因子IC值
    plt.figure(figsize=(14, 8))
    colors = ['red' if ic < 0 else 'green' for ic in btc_ics]
    bars = plt.bar(range(len(factors)), btc_ics, color=colors, alpha=0.7)

    plt.title('BTC 高频因子 IC值排序', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('因子排名', fontsize=14, labelpad=10)
    plt.ylabel('IC值', fontsize=14, labelpad=10)
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.axhline(y=0, color='black', linestyle='-', linewidth=1.5)

    plt.xticks(range(len(factors)), factors, rotation=45, ha='right', fontsize=10)

    # 添加数值标签
    for i, (bar, ic) in enumerate(zip(bars, btc_ics)):
        plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.0005,
                f'{ic:.4f}', ha='center', va='bottom' if ic > 0 else 'top', fontsize=9)

    plt.tight_layout()
    plt.savefig('chinese_demo_results/btc_ic_ranking.png', dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

    # 图表2: ETH因子IC值
    plt.figure(figsize=(14, 8))
    colors = ['red' if ic < 0 else 'green' for ic in eth_ics]
    bars = plt.bar(range(len(factors)), eth_ics, color=colors, alpha=0.7)

    plt.title('ETH 高频因子 IC值排序', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('因子排名', fontsize=14, labelpad=10)
    plt.ylabel('IC值', fontsize=14, labelpad=10)
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.axhline(y=0, color='black', linestyle='-', linewidth=1.5)

    plt.xticks(range(len(factors)), factors, rotation=45, ha='right', fontsize=10)

    # 添加数值标签
    for i, (bar, ic) in enumerate(zip(bars, eth_ics)):
        plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.0005,
                f'{ic:.4f}', ha='center', va='bottom' if ic > 0 else 'top', fontsize=9)

    plt.tight_layout()
    plt.savefig('chinese_demo_results/eth_ic_ranking.png', dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

    # 图表3: BTC vs ETH 对比
    plt.figure(figsize=(12, 8))
    plt.scatter(btc_ics, eth_ics, s=80, alpha=0.7, color='purple', edgecolors='black')

    # 添加对角线
    min_ic = min(min(btc_ics), min(eth_ics))
    max_ic = max(max(btc_ics), max(eth_ics))
    plt.plot([min_ic, max_ic], [min_ic, max_ic], 'r--', alpha=0.8, linewidth=2)

    # 标注因子名称
    for i, (factor, btc_ic, eth_ic) in enumerate(zip(factors, btc_ics, eth_ics)):
        plt.annotate(factor[:8], (btc_ic, eth_ic),
                   xytext=(5, 5), textcoords='offset points',
                   fontsize=8, ha='left', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))

    plt.title('BTC vs ETH 高频因子IC值对比', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('BTC IC值', fontsize=14, labelpad=10)
    plt.ylabel('ETH IC值', fontsize=14, labelpad=10)
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.axhline(y=0, color='black', linestyle='-', linewidth=1)
    plt.axvline(x=0, color='black', linestyle='-', linewidth=1)

    plt.tight_layout()
    plt.savefig('chinese_demo_results/btc_eth_comparison.png', dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

    # 图表4: 因子类别统计
    categories = ['微观结构', '波动率', '成交量', '技术指标']
    counts = [19, 20, 25, 6]
    colors = plt.cm.Set3(np.linspace(0, 1, len(categories)))

    plt.figure(figsize=(10, 6))
    bars = plt.bar(categories, counts, color=colors, alpha=0.8, edgecolor='navy', linewidth=1)

    plt.title('高频因子类别分布', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('因子类别', fontsize=14, labelpad=10)
    plt.ylabel('因子数量', fontsize=14, labelpad=10)
    plt.grid(True, alpha=0.3, linestyle='--')

    # 添加数值标签
    for i, (bar, count) in enumerate(zip(bars, counts)):
        plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                f'{count}', ha='center', va='bottom', fontsize=12, fontweight='bold')

    plt.tight_layout()
    plt.savefig('chinese_demo_results/category_distribution.png', dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

    print("✅ 中文图表演示完成！")
    print("📁 图表已保存到 chinese_demo_results/ 目录")
    print("\n📊 生成的文件:")
    print("  - btc_ic_ranking.png           # BTC因子IC排序")
    print("  - eth_ic_ranking.png           # ETH因子IC排序")
    print("  - btc_eth_comparison.png      # BTC vs ETH对比")
    print("  - category_distribution.png   # 因子类别分布")

if __name__ == "__main__":
    create_simple_charts()