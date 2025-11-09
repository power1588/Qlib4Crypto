# Qlib 安装和使用指南

## 📋 环境信息

- **Python版本**: 3.12.12
- **包管理器**: uv 0.9.5
- **安装目录**: `/Users/powerair/Work/factors_zoo/.venv`
- **Qlib版本**: 0.0.2.dev20

## 🚀 快速开始

### 1. 激活虚拟环境

```bash
source .venv/bin/activate
```

### 2. 验证安装

```bash
python -c "import qlib; print('Qlib安装成功!')"
python test_qlib.py
```

### 3. 已安装的主要依赖

```
qlib>=0.0.2.dev20
pandas>=2.3.3
numpy>=2.3.4
matplotlib>=3.10.7
scikit-learn>=1.7.2
torch>=2.9.0
torchvision>=0.24.0
requests>=2.32.5
plotly>=6.4.0
statsmodels>=0.14.5
```

## 📖 使用示例

### 基础使用

```python
import qlib
from qlib.constant import REG_CN

# 初始化Qlib (需要数据)
# qlib.init(provider_uri='~/.qlib/qlib_data/cn_data', region=REG_CN)
```

### 数据处理示例

```python
import pandas as pd
import numpy as np

# 创建示例数据
dates = pd.date_range('2020-01-01', '2020-12-31', freq='D')
prices = np.random.randn(len(dates)) * 0.02 + 100

df = pd.DataFrame({
    'close': prices,
    'volume': np.random.randint(1000, 10000, len(dates))
}, index=dates)

print(f"数据形状: {df.shape}")
print(f"前5行数据:\n{df.head()}")
```

## 📦 下载数据

要使用Qlib的完整功能，需要下载相应的数据：

### 中国市场数据
```bash
mkdir -p ~/.qlib/qlib_data
cd ~/.qlib/qlib_data
# 下载中国股票数据 (约1.5GB)
wget https://github.com/chenditc/investment_data/releases/latest/download/cn_data.tar.gz
tar -xzf cn_data.tar.gz
```

### 美国市场数据
```bash
# 下载美股数据
wget https://github.com/chenditc/investment_data/releases/latest/download/us_data.tar.gz
tar -xzf us_data.tar.gz
```

## 🔧 常用命令

### 环境管理
```bash
# 激活环境
source .venv/bin/activate

# 退出环境
deactivate

# 查看已安装包
pip list

# 安装新包
uv add package_name
```

### 项目管理
```bash
# 查看项目配置
cat pyproject.toml

# 运行测试
python test_qlib.py
```

## 📚 学习资源

1. **官方文档**: https://github.com/microsoft/qlib
2. **快速开始**: https://qlib.readthedocs.io/en/latest/
3. **示例代码**: https://github.com/microsoft/qlib/tree/main/examples
4. **数据文档**: https://qlib.readthedocs.io/en/latest/component/data.html

## ⚠️ 注意事项

1. **数据准备**: 首次使用需要下载相应的金融数据
2. **内存要求**: Qlib运行时需要较多内存，建议至少8GB
3. **网络环境**: 部分数据下载可能需要稳定的网络连接
4. **版本兼容**: 不同版本的Qlib可能存在API差异

## 🛠️ 故障排除

### 常见问题

1. **模块导入错误**
   ```bash
   # 重新安装
   uv remove qlib
   uv add qlib
   ```

2. **数据下载失败**
   - 检查网络连接
   - 尝试使用代理或镜像源

3. **内存不足**
   - 减少数据集大小
   - 增加系统虚拟内存

## 📞 获取帮助

- **GitHub Issues**: https://github.com/microsoft/qlib/issues
- **文档网站**: https://qlib.readthedocs.io/
- **社区讨论**: https://github.com/microsoft/qlib/discussions