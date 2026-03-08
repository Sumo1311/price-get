#!/usr/bin/env python3
"""
测试Safari浏览器检测
"""

import sys
from pathlib import Path

print("="*60)
print("Safari浏览器检测测试")
print("="*60)

# 测试1: 检查/Applications/Safari.app
print("\n1. 检查 /Applications/Safari.app:")
safari_path = Path("/Applications/Safari.app")
if safari_path.exists():
    print(f"   ✓ 找到: {safari_path}")
    print(f"   ✓ 是目录: {safari_path.is_dir()}")
else:
    print(f"   ✗ 未找到")

# 测试2: 检查~/Applications/Safari.app
print("\n2. 检查 ~/Applications/Safari.app:")
user_safari_path = Path("~/Applications/Safari.app").expanduser()
if user_safari_path.exists():
    print(f"   ✓ 找到: {user_safari_path}")
else:
    print(f"   ✗ 未找到")

# 测试3: 检查Safari驱动是否可工作
print("\n3. 尝试导入selenium并创建Safari driver:")
try:
    from selenium import webdriver
    print("   ✓ selenium导入成功")
    
    print("\n尝试创建Safari driver (这将打开Safari浏览器)...")
    try:
        driver = webdriver.Safari()
        print("   ✓ Safari driver创建成功!")
        driver.get("https://www.apple.com")
        print(f"   ✓ 已访问: {driver.title}")
        driver.quit()
        print("   ✓ 浏览器已关闭")
    except Exception as e:
        print(f"   ✗ Safari driver创建失败: {e}")
        print("\n提示: 请确保:")
        print("  1. Safari浏览器已打开")
        print("  2. 在Safari菜单中: 开发 → 允许远程自动化")
        print("  3. 首次运行时可能需要在系统偏好设置中授权")
        
except ImportError:
    print("   ✗ selenium未安装")

print("\n" + "="*60)
