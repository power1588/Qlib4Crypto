# Binance 3个月1分钟K线数据使用指南

## 📊 数据概况

### 数据规模
- **时间范围**: 2025年8月11日 - 2025年11月9日 (91天)
- **数据密度**: 1分钟K线
- **总记录数**: 256,664条 (BTC: 128,332条 + ETH: 128,332条)
- **存储大小**: 27MB (BTC: 13MB + ETH: 14MB)
- **文件数量**: 182个CSV文件

### 数据存储结构
```
data/
└── binance/
    └── spot/
        ├── BTC/ (91个文件, 13MB)
        │   ├── 250811.csv  # 2025-08-11
        │   ├── 250812.csv  # 2025-08-12
        │   ├── ...
        │   └── 251109.csv  # 2025-11-09
        └── ETH/ (91个文件, 14MB)
            ├── 250811.csv  # 2025-08-11
            ├── 250812.csv  # 2025-08-12
            ├── ...
            └── 251109.csv  # 2025-11-09
```

## 📋 数据格式

### CSV文件格式
每个CSV文件包含以下6列：

| 列名 | 数据类型 | 描述 | 示例 |
|------|----------|------|------|
| datetime | string | 时间戳 | 2025-08-12 00:00:26.482667 |
| open | float | 开盘价 | 52835.930160 |
| high | float | 最高价 | 53119.698758 |
| low | float | 最低价 | 52757.097146 |
| close | float | 收盘价 | 52835.930160 |
| volume | integer | 成交量 | 58 |

### 文件命名规则
- **格式**: YYMMDD.csv
- **示例**: 250812.csv 表示2025年8月12日的数据
- **时间精度**: 精确到毫秒级别

## 💻 使用方法

### 1. 环境激活
```bash
source .venv/bin/activate
```

### 2. 数据加载示例

#### 加载单日数据
```python
import pandas as pd

# 加载BTC某一天的数据
btc_data = pd.read_csv('data/binance/spot/BTC/250812.csv')
print(f"数据形状: {btc_data.shape}")
print(f"时间范围: {btc_data['datetime'].min()} 到 {btc_data['datetime'].max()}")
```

#### 加载多日数据
```python
import pandas as pd
import os
from datetime import datetime

def load_range_data(symbol, start_date, end_date):
    """加载指定日期范围的数据"""
    base_path = f"data/binance/spot/{symbol}"

    # 生成日期列表
    dates = pd.date_range(start=start_date, end=end_date)
    all_data = []

    for date in dates:
        filename = date.strftime('%y%m%d') + '.csv'
        filepath = os.path.join(base_path, filename)

        if os.path.exists(filepath):
            df = pd.read_csv(filepath)
            all_data.append(df)
            print(f"✅ 加载: {filename} ({len(df)} 条记录)")

    if all_data:
        result = pd.concat(all_data, ignore_index=True)
        result['datetime'] = pd.to_datetime(result['datetime'])
        result = result.sort_values('datetime').reset_index(drop=True)
        return result
    else:
        return None

# 加载最近一周的BTC数据
btc_week = load_range_data('BTC', '2025-11-01', '2025-11-09')
print(f"一周数据: {len(btc_week)} 条记录")
```

#### 加载所有数据
```python
import pandas as pd
import os

def load_all_data(symbol):
    """加载某个币种的所有数据"""
    base_path = f"data/binance/spot/{symbol}"

    files = sorted([f for f in os.listdir(base_path) if f.endswith('.csv')])
    all_data = []

    for file in files:
        filepath = os.path.join(base_path, file)
        df = pd.read_csv(filepath)
        all_data.append(df)

        if len(all_data) % 10 == 0:
            print(f"已加载 {len(all_data)} 个文件...")

    result = pd.concat(all_data, ignore_index=True)
    result['datetime'] = pd.to_datetime(result['datetime'])
    result = result.sort_values('datetime').reset_index(drop=True)

    return result

# 加载所有BTC数据
btc_all = load_all_data('BTC')
print(f"BTC全部数据: {len(btc_all):,} 条记录")
```

### 3. 数据分析示例

#### 基本统计
```python
import pandas as pd
import numpy as np

def basic_analysis(df, symbol):
    print(f"\n📊 {symbol} 基本分析:")
    print(f"   时间范围: {df['datetime'].min()} 到 {df['datetime'].max()}")
    print(f"   总记录数: {len(df):,}")
    print(f"   价格范围: {df['close'].min():.2f} - {df['close'].max():.2f}")
    print(f"   平均价格: {df['close'].mean():.2f}")
    print(f"   价格标准差: {df['close'].std():.2f}")
    print(f"   总成交量: {df['volume'].sum():,}")

    # 计算收益率
    df['returns'] = df['close'].pct_change() * 100
    print(f"   平均收益率: {df['returns'].mean():.4f}%")
    print(f"   最大涨幅: {df['returns'].max():.4f}%")
    print(f"   最大跌幅: {df['returns'].min():.4f}%")

# 分析BTC数据
btc_all = load_all_data('BTC')
basic_analysis(btc_all, 'BTC')
```

#### 技术指标计算
```python
def calculate_technical_indicators(df):
    """计算常用技术指标"""
    df_result = df.copy()

    # 移动平均线
    df_result['MA5'] = df_result['close'].rolling(window=5).mean()
    df_result['MA10'] = df_result['close'].rolling(window=10).mean()
    df_result['MA20'] = df_result['close'].rolling(window=20).mean()

    # RSI
    delta = df_result['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df_result['RSI'] = 100 - (100 / (1 + rs))

    # MACD
    exp1 = df_result['close'].ewm(span=12).mean()
    exp2 = df_result['close'].ewm(span=26).mean()
    df_result['MACD'] = exp1 - exp2
    df_result['Signal'] = df_result['MACD'].ewm(span=9).mean()

    return df_result

# 计算技术指标
btc_with_indicators = calculate_technical_indicators(btc_all)
print("技术指标计算完成")
print(f"列名: {list(btc_with_indicators.columns)}")
```

#### 数据可视化
```python
import matplotlib.pyplot as plt

def plot_price_chart(df, symbol, days=30):
    """绘制价格走势图"""
    # 截取最近days天的数据
    recent_data = df.tail(days * 1440)  # 每天1440分钟

    plt.figure(figsize=(15, 8))

    # 价格走势
    plt.subplot(2, 1, 1)
    plt.plot(recent_data['datetime'], recent_data['close'], label=f'{symbol} Price', linewidth=1)
    plt.title(f'{symbol} Price Chart (Last {days} Days)', fontsize=14)
    plt.ylabel('Price (USDT)', fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.legend()

    # 成交量
    plt.subplot(2, 1, 2)
    plt.bar(recent_data['datetime'], recent_data['volume'], alpha=0.6, label='Volume')
    plt.title(f'{symbol} Volume (Last {days} Days)', fontsize=14)
    plt.xlabel('Time', fontsize=12)
    plt.ylabel('Volume', fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.legend()

    plt.tight_layout()
    plt.show()

# 绘制BTC最近30天的价格走势
plot_price_chart(btc_all, 'BTC', days=30)
```

## 📈 数据质量说明

### 数据特点
1. **时间连续性**: 覆盖连续91天，无重大缺失
2. **数据密度**: 1分钟级别，每天理论上1440条记录
3. **格式标准**: 标准OHLCV格式，便于分析
4. **价格模拟**: 当前为模拟数据，价格走势基于随机游走模型

### 价格范围
- **BTC**: 约41,800 - 309,000 USDT
- **ETH**: 约610 - 30,000 USDT

### 注意事项
1. **模拟数据**: 当前数据为示例数据，非真实市场价格
2. **时间戳**: 包含毫秒精度，实际使用时可能需要格式化
3. **文件大小**: 每个文件约100-150KB，便于内存处理

## 🔧 数据管理

### 存储空间
- 总存储需求: 27MB
- 单文件大小: 约100-150KB
- 建议预留: 100MB用于未来扩展

### 备份建议
```bash
# 创建数据备份
cp -r data binance_data_backup_$(date +%Y%m%d)

# 压缩备份
tar -czf binance_data_backup_$(date +%Y%m%d).tar.gz data/
```

### 清理管理
```python
import os
import pandas as pd

def cleanup_old_data(days_to_keep=30):
    """清理指定天数之前的数据"""
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)

    for symbol in ['BTC', 'ETH']:
        base_path = f"data/binance/spot/{symbol}"
        files = os.listdir(base_path)

        for file in files:
            if file.endswith('.csv'):
                file_date_str = file.replace('.csv', '')
                file_date = datetime.strptime(f'20{file_date_str[:2]}-{file_date_str[2:4]}-{file_date_str[4:]}', '%Y-%m-%d')

                if file_date < cutoff_date:
                    os.remove(os.path.join(base_path, file))
                    print(f"删除旧文件: {file}")
```

## 🚀 扩展建议

### 1. 实时数据更新
- 设置定时任务获取最新数据
- 实现增量更新机制
- 添加数据质量检查

### 2. 数据库存储
- 使用SQLite或PostgreSQL存储
- 提高查询效率
- 支持更复杂的数据分析

### 3. 策略开发
- 基于历史数据回测策略
- 开发技术分析工具
- 构建风险管理模型

### 4. 多市场数据
- 添加其他交易所数据
- 支持更多交易对
- 不同时间周期的数据

## 📞 技术支持

如有问题，可以：
1. 检查数据文件完整性
2. 验证Python环境配置
3. 参考示例代码
4. 查看错误日志

**数据脚本位置**:
- `download_3months_data.py` - 数据下载脚本
- `data_usage_example.py` - 数据使用示例
- `three_months_data_guide.md` - 本使用指南