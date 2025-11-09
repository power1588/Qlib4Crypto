# 高频因子分析系统

150个1分钟高频因子计算、模型训练和对比分析系统

## 🎯 项目概述

本项目专门针对加密货币高频交易设计，实现了150个1分钟级别的量价因子计算，支持多种机器学习模型（OLS、XGBoost、随机森林）的训练和对比分析。

### 核心特性

- ✅ **150个高频因子**：涵盖动量、反转、成交量、技术指标、波动率和市场微观结构等6大类
- 🚀 **1分钟级别**：专为高频交易设计的1分钟K线数据因子
- 🤖 **多模型支持**：OLS线性模型、Ridge、Lasso、XGBoost、随机森林
- 📊 **专业可视化**：支持中文显示的专业金融图表
- 🔍 **IC/IR分析**：完整的因子评价指标体系
- 📈 **模型对比**：系统的模型性能对比框架

## 📁 项目结构

```
factors_zoo/
├── src/                          # 源代码目录
│   ├── factors/                  # 因子计算模块
│   │   ├── __init__.py
│   │   └── factor_calculator.py  # 150个高频因子计算器
│   ├── utils/                    # 工具模块
│   │   ├── __init__.py
│   │   ├── data_preprocessor.py  # 数据预处理
│   │   └── visualization.py      # 可视化工具
│   ├── models/                   # 模型模块
│   │   ├── __init__.py
│   │   └── model_trainer.py      # 模型训练器
│   └── __init__.py
├── data/                         # 数据目录
│   └── binance/spot/            # Binance现货数据
├── analysis_results/            # 分析结果目录
├── tests/                       # 测试目录
├── docs/                        # 文档目录
├── examples/                    # 示例代码
├── main.py                      # 主程序入口
├── requirements.txt             # 依赖包列表
├── pyproject.toml              # 项目配置
└── README.md                   # 项目说明
```

## 🚀 快速开始

### 环境要求

- Python 3.8+
- pip 或 uv

### 安装依赖

```bash
# 使用uv安装（推荐）
uv venv --python 3.12
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt

# 或使用pip
pip install -r requirements.txt
```

### 运行分析

```bash
# 运行主程序
python main.py
```

## 📊 因子分类

### 1. 动量因子 (10个)
- 1分钟、3分钟、5分钟、10分钟、15分钟、30分钟、60分钟动量
- 动量强度、动量加速度、相对动量

### 2. 反转因子 (10个)
- 多时间框架反转指标
- 价格偏离度、高低价反转信号
- 成交量加权反转

### 3. 成交量因子 (10个)
- 成交量变化率、移动平均
- 价量相关性、买卖压力
- VWAP及其偏离度

### 4. 技术指标因子 (10个)
- RSI、布林带、MACD、CCI
- 随机指标、威廉姆斯指标
- ATR、价格通道

### 5. 波动率因子 (10个)
- 收益率波动率、Garman-Klass
- Parkinson、Rogers-Satchell
- Yang-Zhang波动率估计

### 6. 市场微观结构因子 (100个)
- **高级波动率因子 (20个)**：多尺度波动率、波动率偏度等
- **微观结构因子 (40个)**：Amihud非流动性、Kyle's Lambda、Roll spread、VPIN等
- **高阶矩因子 (20个)**：偏度、峰度、Jarque-Bera检验等
- **流动性因子 (20个)**：换手率、有效价差、流动性评分等

## 🤖 支持的模型

### 线性模型
- **OLS线性回归**：经典因子模型
- **Ridge回归**：L2正则化
- **Lasso回归**：L1正则化

### 集成模型
- **XGBoost**：梯度提升决策树
- **随机森林**：Bagging集成方法

### 评价指标
- **IC (信息系数)**：因子与收益率的相关性
- **IR (信息比率)**：IC的稳定性指标
- **RankIC**：排序相关性
- **RankIR**：排序信息比率

## 📈 可视化功能

### 因子分析图表
- IC值排序图
- 因子类别表现对比
- IC分布分析
- 因子相关性热力图
- 综合分析仪表板

### 模型对比图表
- 多模型性能对比
- 特征重要性排序
- 预测结果对比

## 💡 使用示例

### 基础因子计算

```python
from src.factors import HighFrequencyFactorCalculator
from src.utils import DataPreprocessor

# 加载数据
preprocessor = DataPreprocessor()
data = preprocessor.load_data_from_directory('data/binance/spot', 'BTCUSDT')
clean_data = preprocessor.clean_data(data)

# 计算因子
calculator = HighFrequencyFactorCalculator()
factors = calculator.calculate_all_factors(clean_data)
```

### 模型训练

```python
from src.models import ModelTrainer

# 准备数据
trainer = ModelTrainer()
data_dict = trainer.prepare_data(clean_data)

# 训练OLS模型
ols_results = trainer.train_ols_model(data_dict, model_type='linear')

# 训练XGBoost模型
xgb_results = trainer.train_xgboost_model(data_dict)

# 模型对比
comparison = trainer.compare_models()
print(comparison)
```

### 可视化分析

```python
from src.utils import FactorVisualizer

visualizer = FactorVisualizer()

# IC排序图
visualizer.plot_ic_ranking(ic_data, 'BTCUSDT')

# 因子类别表现
visualizer.plot_factor_category_performance(factor_data, factor_categories, 'BTCUSDT')
```

## 🔧 配置说明

### 数据格式
- **支持格式**：CSV文件
- **数据频率**：1分钟K线
- **必需列**：open, high, low, close, volume
- **时间格式**：YYYY-MM-DD HH:MM:SS

### 数据目录结构
```
data/
└── binance/spot/
    ├── BTCUSDT/
    │   ├── 231101.csv
    │   ├── 231102.csv
    │   └── ...
    └── ETHUSDT/
        ├── 231101.csv
        ├── 231102.csv
        └── ...
```

## 📋 开发计划

- [ ] 支持更多数据源 (Binance Future, OKX, Bybit)
- [ ] 增加实时因子计算
- [ ] 添加更多机器学习模型 (LightGBM, CatBoost)
- [ ] 实现因子选择算法
- [ ] 添加回测框架
- [ ] 支持分布式计算

## 🤝 贡献指南

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 📞 联系方式

如有问题或建议，请通过以下方式联系：

- 📧 Email: [your-email@example.com]
- 🐛 Issues: [GitHub Issues](https://github.com/your-username/factors_zoo/issues)

## ⚠️ 免责声明

本项目仅供学习和研究使用，不构成投资建议。使用本系统进行实际交易的风险由用户自行承担。

---

**开发团队**：Claude Code
**最后更新**：2025年11月9日
**版本**：v1.0.0