# CPU价格采集与分析系统

一个用于采集、处理和分析CPU价格的完整数据流程系统。

## 项目结构

```
cpu/
├── config.py          # 配置管理模块
├── utils.py           # 工具函数模块
├── main.py            # 统一主程序入口
├── requirements.txt   # 项目依赖
├── run.sh             # macOS/Linux启动脚本
├── run.bat            # Windows启动脚本
├── data/              # 数据目录
├── ana/               # 分析结果目录
└── result/            # 最终结果目录
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行完整流程

**macOS/Linux:**
```bash
./run.sh
```

**Windows:**
```cmd
run.bat
```

### 3. 单独执行某个步骤

```bash
# 执行所有步骤
python main.py all

# 执行单个步骤（1-9）
python main.py 1    # 数据采集
python main.py 2    # 数据处理
...
```

## 流程说明

| 步骤 | 名称 | 功能 |
|------|------|------|
| 1 | 数据采集 | 从goofish.com爬取CPU价格 |
| 2 | 数据处理 | 清洗和展开数据 |
| 3 | 价格过滤 | 基于基准价格过滤异常值 |
| 4 | IQR清洗 | 使用IQR方法检测异常值 |
| 5 | DBSCAN聚类 | 使用DBSCAN聚类检测异常值 |
| 6 | 生成结果 | 生成最终价格结果 |
| 7 | 追加到销售数据 | 将结果追加到cpu_sale.csv |
| 8 | 格式化输出 | 格式化输出数据 |
| 9 | 检查CSV | 检查和清理最终CSV |

## 配置

所有配置项都在 `config.py` 中，可以根据需要修改。

## 优化内容

1. **统一入口**: 整合9个独立脚本为一个主程序
2. **配置管理**: 统一管理所有配置项
3. **跨平台支持**: 支持macOS/Linux/Windows
4. **代码优化**: 消除重复代码，提高可维护性
5. **路径处理**: 使用Pathlib处理路径，解决跨平台兼容性
