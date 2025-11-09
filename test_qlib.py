#!/usr/bin/env python3
"""
Qlib功能测试脚本
"""

import qlib
import pandas as pd
import numpy as np

def test_qlib_import():
    """测试Qlib导入"""
    print("✅ Qlib导入成功")
    print(f"Qlib模块路径: {qlib.__file__}")
    return True

def test_qlib_components():
    """测试Qlib主要组件"""
    print("\n🔍 测试Qlib主要组件:")

    # 测试QApi
    try:
        from qlib.api import QApi
        print("  ✅ QApi导入成功")
    except Exception as e:
        print(f"  ❌ QApi导入失败: {e}")

    # 测试QFacade
    try:
        from qlib.qfacade import QFacade
        print("  ✅ QFacade导入成功")
    except Exception as e:
        print(f"  ❌ QFacade导入失败: {e}")

    return True

def test_basic_functionality():
    """测试基本功能"""
    print("\n🧪 测试基本功能:")

    # 测试数据创建
    try:
        dates = pd.date_range('2020-01-01', '2020-12-31', freq='D')
        prices = np.random.randn(len(dates)) * 0.02 + 100
        df = pd.DataFrame({
            'close': prices,
            'volume': np.random.randint(1000, 10000, len(dates))
        }, index=dates)
        print("  ✅ 测试数据创建成功")
        print(f"     数据形状: {df.shape}")
        return df
    except Exception as e:
        print(f"  ❌ 测试数据创建失败: {e}")
        return None

def main():
    """主测试函数"""
    print("🚀 开始Qlib功能测试")
    print("=" * 50)

    # 测试导入
    if not test_qlib_import():
        return

    # 测试组件
    test_qlib_components()

    # 测试基本功能
    test_df = test_basic_functionality()

    print("\n" + "=" * 50)
    print("✨ 测试完成！")
    print("\n📝 注意事项:")
    print("1. 这是一个基础的Qlib安装测试")
    print("2. 要使用完整功能，需要下载和配置数据")
    print("3. 建议访问Qlib官方文档了解更多功能")
    print("   https://github.com/microsoft/qlib")

if __name__ == "__main__":
    main()