#!/usr/bin/env python3
"""
CPU价格数据爬取与分析系统 - 快速入门程序
简化用户使用流程，提供友好的操作界面
"""

import sys
import os
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def check_dependencies():
    """检查依赖是否安装"""
    required_modules = [
        'selenium',
        'pandas',
        'numpy',
        'matplotlib',
        'tqdm',
        'scikit-learn',
        'fake_useragent'
    ]
    
    missing = []
    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing.append(module)
    
    if missing:
        logger.warning(f"⚠️  发现缺失的依赖: {', '.join(missing)}")
        logger.info("正在自动安装依赖...")
        
        import subprocess
        try:
            subprocess.check_call([
                sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'
            ])
            logger.info("✓ 依赖安装完成！")
        except Exception as e:
            logger.error(f"✗ 依赖安装失败: {e}")
            return False
    
    return True


def show_menu():
    """显示主菜单"""
    print("\n" + "="*60)
    print("     CPU价格数据爬取与分析系统 v2.0")
    print("="*60)
    print("\n请选择操作:")
    print("  1. 完整运行 - 数据采集 + 处理 + 分析 + 可视化")
    print("  2. 数据采集 (使用Safari浏览器)")
    print("  3. 数据分析与可视化 (使用已有数据)")
    print("  4. 查看使用说明")
    print("  0. 退出")
    print("="*60)


def main():
    """主程序"""
    print("🚀 欢迎使用CPU价格数据爬取与分析系统！")
    
    # 检查依赖
    if not check_dependencies():
        logger.error("依赖不完整，请手动运行: pip3 install -r requirements.txt")
        return 1
    
    while True:
        show_menu()
        choice = input("\n请输入选项 (0-4): ").strip()
        
        if choice == "0":
            print("\n👋 感谢使用，再见！")
            break
        
        elif choice == "1":
            print("\n📋 开始完整运行流程...")
            print("\n注意:")
            print("  • 系统将自动检测Safari浏览器")
            print("  • 如果Safari可用，将使用真实数据")
            print("  • 否则将使用模拟数据进行演示")
            
            confirm = input("\n是否继续? (y/n): ").strip().lower()
            if confirm == 'y':
                try:
                    from integrated_pipeline import CPUDataPipeline
                    pipeline = CPUDataPipeline()
                    pipeline.run(use_mock=None)
                    print("\n✅ 完整流程执行完成！")
                    print("\n生成的文件:")
                    print("  • 处理日志: logs/processing_log_*.json")
                    print("  • 处理报告: reports/pipeline_report.json")
                    print("  • 可视化图表: visualizations/*.png")
                    print("  • HTML报告: visualizations/visualization_report.html")
                except Exception as e:
                    logger.error(f"执行失败: {e}")
        
        elif choice == "2":
            print("\n🌐 开始数据采集...")
            print("\n要求:")
            print("  • 确保Safari浏览器已安装")
            print("  • 在Safari中启用远程自动化:")
            print("    1. 打开Safari")
            print("    2. 菜单: 开发 → 允许远程自动化")
            
            confirm = input("\n是否继续? (y/n): ").strip().lower()
            if confirm == 'y':
                try:
                    from main import step1_crawl
                    step1_crawl()
                    print("\n✅ 数据采集完成！")
                except Exception as e:
                    logger.error(f"数据采集失败: {e}")
        
        elif choice == "3":
            print("\n📊 开始数据分析与可视化...")
            print("\n将使用模拟数据进行演示")
            
            confirm = input("\n是否继续? (y/n): ").strip().lower()
            if confirm == 'y':
                try:
                    from integrated_pipeline import CPUDataPipeline
                    pipeline = CPUDataPipeline()
                    pipeline.run(use_mock=True)
                    print("\n✅ 分析与可视化完成！")
                except Exception as e:
                    logger.error(f"分析失败: {e}")
        
        elif choice == "4":
            print("\n📖 使用说明:")
            print("\n系统架构:")
            print("  • config.py         - 系统配置")
            print("  • utils.py          - 工具函数")
            print("  • data_processor.py - 数据处理核心")
            print("  • data_visualizer.py - 数据可视化")
            print("  • integrated_pipeline.py - 完整集成流水线")
            print("  • main.py           - 分步执行程序")
            print("  • start.py          - 本程序 (快速入门)")
            
            print("\n目录结构:")
            print("  • data/      - 原始数据和处理后数据")
            print("  • ana/       - 分析结果")
            print("  • result/    - 最终结果")
            print("  • logs/      - 处理日志")
            print("  • reports/   - 分析报告")
            print("  • visualizations/ - 可视化图表")
            
            print("\n常用命令:")
            print("  • python3 start.py                - 运行本程序")
            print("  • python3 integrated_pipeline.py  - 运行完整流水线")
            print("  • python3 main.py all             - 分步执行所有步骤")
        
        else:
            print("\n❌ 无效的选项，请重新输入！")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
