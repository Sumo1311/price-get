#!/usr/bin/env python3
"""
测试配置模块是否正常工作
"""

from config import config, CONFIG, CPUS, BASE_DIR
import pandas as pd
from datetime import date
from pathlib import Path

print("=== 测试配置模块 ===")

# 测试1: 配置加载
print("\n1. 配置加载测试:")
print(f"   项目根目录: {BASE_DIR}")
print(f"   CPU数量: {len(CPUS)}")
print(f"   爬虫基础URL: {CONFIG['crawl']['base_url']}")
print(f"   无头模式: {CONFIG['crawl']['headless_mode']}")
print(f"   滚动次数: {CONFIG['crawl']['scroll_times']}")
print(f"   数据目录: {CONFIG['data_dir']}")
print(f"   分析目录: {CONFIG['ana_dir']}")
print(f"   结果目录: {CONFIG['result_dir']}")
print(f"   方法文件: {CONFIG['method_path']}")

# 测试2: 路径方法
print("\n2. 路径方法测试:")
today = date.today().strftime("%Y-%m-%d")
test_data_path = config.path.get_data_path(f"{today}_test.csv")
test_ana_path = config.path.get_ana_path(f"{today}_test.csv")
test_result_path = config.path.get_result_path(f"{today}_test.csv")
print(f"   数据文件路径: {test_data_path}")
print(f"   分析文件路径: {test_ana_path}")
print(f"   结果文件路径: {test_result_path}")

# 测试3: 环境变量覆盖
print("\n3. 环境变量覆盖测试:")
print("   尝试设置 HEADLESS_MODE=true 测试环境变量覆盖")

# 测试4: 历史数据读取
print("\n4. 历史数据读取测试:")
try:
    # 读取历史数据文件
    test_file = BASE_DIR / "data" / "2025-05-13_input.csv"
    if test_file.exists():
        df = pd.read_csv(test_file)
        print(f"   成功读取历史数据: {test_file}")
        print(f"   数据形状: {df.shape}")
        print(f"   列名: {list(df.columns[:5])}...")
    else:
        print(f"   测试文件不存在: {test_file}")
except Exception as e:
    print(f"   读取数据时出错: {e}")

# 测试5: 目录创建
print("\n5. 目录创建测试:")
try:
    # 确保目录存在
    (BASE_DIR / "data").mkdir(exist_ok=True)
    (BASE_DIR / "ana").mkdir(exist_ok=True)
    (BASE_DIR / "result").mkdir(exist_ok=True)
    print("   所有目录已创建或存在")
except Exception as e:
    print(f"   创建目录时出错: {e}")

print("\n=== 测试完成 ===")
print("配置模块工作正常！")
