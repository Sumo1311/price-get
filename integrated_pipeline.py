#!/usr/bin/env python3
"""
CPU价格数据完整处理流水线
整合数据爬取、处理、分析、可视化，包含进度条功能
"""

import sys
import time
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from tqdm import tqdm
import pandas as pd
import numpy as np

from config import CONFIG, CPUS, BASE_DIR
from utils import get_today_str, get_filename, load_price_benchmark
from data_processor import PriceDataProcessor, ProcessingConfig, DataQualityEvaluator
from data_visualizer import PriceDataVisualizer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PipelineProgress:
    """流水线进度管理器"""
    
    def __init__(self):
        self.stages = [
            "初始化",
            "数据采集",
            "数据处理",
            "价格过滤",
            "异常值检测",
            "统计分析",
            "数据可视化",
            "生成报告",
            "完成"
        ]
        self.current_stage = 0
        self.stage_progress = 0
        self.total_items = 0
        self.current_item = 0
    
    def start_stage(self, stage_name: str, total_items: int = 0):
        """开始新阶段"""
        if stage_name in self.stages:
            self.current_stage = self.stages.index(stage_name)
        self.total_items = total_items
        self.current_item = 0
        logger.info(f"{'='*60}")
        logger.info(f"阶段 {self.current_stage + 1}/{len(self.stages)}: {stage_name}")
        logger.info(f"{'='*60}")
    
    def update_item(self, increment: int = 1):
        """更新项目进度"""
        self.current_item += increment
        if self.total_items > 0:
            progress = (self.current_item / self.total_items) * 100
            logger.info(f"进度: {self.current_item}/{self.total_items} ({progress:.1f}%)")
    
    def finish_stage(self):
        """完成当前阶段"""
        logger.info(f"✓ 阶段完成")
        logger.info("")


class CPUDataPipeline:
    """CPU数据处理完整流水线"""
    
    def __init__(self):
        self.progress = PipelineProgress()
        self.processor = PriceDataProcessor(
            config=ProcessingConfig(
                min_price=10.0,
                max_price=2000.0,
                iqr_multiplier=1.5,
                std_multiplier=2.0
            ),
            log_dir=BASE_DIR / "logs"
        )
        self.visualizer = PriceDataVisualizer(output_dir=BASE_DIR / "visualizations")
        self.crawled_data: Dict[str, List[float]] = {}
        self.processing_stats: List[Any] = []
        self.visualizations: Dict[str, Path] = {}
    
    def _generate_mock_data(self) -> Dict[str, List[float]]:
        """生成模拟数据（用于演示）"""
        logger.info("⚠️  未检测到浏览器，使用模拟数据进行演示")
        
        mock_data = {}
        price_ranges = {
            "i7-8700K": (450, 550),
            "i5-8400": (250, 320),
            "i3-8100": (110, 180),
            "i7-7700": (350, 420),
            "i5-7600K": (220, 280)
        }
        
        for cpu in tqdm(CPUS[:5], desc="生成模拟数据", unit="型号"):
            if cpu in price_ranges:
                min_p, max_p = price_ranges[cpu]
                base_prices = np.random.uniform(min_p, max_p, 8).tolist()
                outliers = [1, 5, 999, 9999]
                mock_data[cpu] = base_prices + outliers
            else:
                mock_data[cpu] = [100, 120, 130, 150, 180, 1, 999]
        
        return mock_data
    
    def run(self, use_mock: bool = None):
        """运行完整流水线"""
        start_time = time.time()
        logger.info("="*60)
        logger.info("CPU价格数据处理流水线")
        logger.info("="*60)
        logger.info(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("")
        
        try:
            self.progress.start_stage("初始化")
            logger.info("初始化处理器和可视化器...")
            time.sleep(0.5)
            self.progress.finish_stage()
            
            self.progress.start_stage("数据采集", total_items=len(CPUS[:5]))
            
            if use_mock is None:
                use_mock = not self._check_safari_available()
                if not use_mock:
                    logger.info("检测到Safari浏览器可用，将使用真实数据")
                else:
                    logger.info("未检测到可用的浏览器，将使用模拟数据")
            
            if use_mock:
                self.crawled_data = self._generate_mock_data()
            else:
                self.crawled_data = self._crawl_data()
            
            self.progress.finish_stage()
            
            self.progress.start_stage("数据处理", total_items=len(self.crawled_data))
            
            all_cleaned_data = {}
            for cpu_model, prices in tqdm(self.crawled_data.items(), desc="处理价格数据", unit="型号"):
                self.progress.update_item()
                cleaned_prices, stats = self.processor.process_cpu_prices(
                    cpu_model=cpu_model,
                    prices=prices,
                    methods=["rule", "iqr"]
                )
                all_cleaned_data[cpu_model] = cleaned_prices
                self.processing_stats.append(stats)
                
                try:
                    dist_path = self.visualizer.plot_price_distribution(
                        original_prices=prices,
                        cleaned_prices=cleaned_prices,
                        cpu_model=cpu_model
                    )
                    self.visualizations[f"{cpu_model} 价格分布"] = dist_path
                    
                    box_path = self.visualizer.plot_boxplot(
                        original_prices=prices,
                        cleaned_prices=cleaned_prices,
                        cpu_model=cpu_model
                    )
                    self.visualizations[f"{cpu_model} 箱线图"] = box_path
                    
                    outliers = [o.value for o in stats.outliers]
                    scatter_path = self.visualizer.plot_outlier_scatter(
                        original_prices=prices,
                        outliers=outliers,
                        cpu_model=cpu_model
                    )
                    self.visualizations[f"{cpu_model} 异常值"] = scatter_path
                except Exception as e:
                    logger.warning(f"可视化生成失败: {e}")
            
            self.progress.finish_stage()
            
            self.progress.start_stage("统计分析")
            logger.info("生成统计报告...")
            
            report = self.processor.get_summary_report()
            logger.info(f"总CPU型号数: {report.get('total_cpus', 0)}")
            logger.info(f"总样本数: {report.get('total_samples', 0)}")
            logger.info(f"总有效样本: {report.get('total_valid_samples', 0)}")
            logger.info(f"总体移除率: {report.get('overall_removal_ratio', 0)*100:.1f}%")
            
            report_path = BASE_DIR / "reports" / "pipeline_report.json"
            report_path.parent.mkdir(exist_ok=True)
            self.processor.export_report(report_path)
            logger.info(f"报告已保存至: {report_path}")
            
            self.progress.finish_stage()
            
            self.progress.start_stage("数据可视化")
            logger.info("生成综合可视化...")
            
            if self.processing_stats:
                try:
                    stats_compare_path = self.visualizer.plot_stats_comparison(self.processing_stats)
                    self.visualizations["统计指标对比"] = stats_compare_path
                except Exception as e:
                    logger.warning(f"统计对比图生成失败: {e}")
            
            self.progress.finish_stage()
            
            self.progress.start_stage("生成报告")
            logger.info("生成HTML报告...")
            
            try:
                html_report_path = self.visualizer.generate_html_report(
                    stats_list=self.processing_stats,
                    visualizations=self.visualizations
                )
                logger.info(f"HTML报告已生成: {html_report_path}")
            except Exception as e:
                logger.warning(f"HTML报告生成失败: {e}")
            
            self.progress.finish_stage()
            
            self.progress.start_stage("完成")
            
            end_time = time.time()
            elapsed = end_time - start_time
            
            logger.info("="*60)
            logger.info("✓ 流水线执行完成！")
            logger.info("="*60)
            logger.info(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            logger.info(f"总耗时: {elapsed:.2f}秒")
            logger.info("")
            logger.info("生成的文件:")
            logger.info(f"  - 处理日志: {BASE_DIR / 'logs' / 'processing_log_*.json'}")
            logger.info(f"  - 处理报告: {report_path}")
            logger.info(f"  - 可视化图表: {BASE_DIR / 'visualizations' / '*.png'}")
            if 'html_report_path' in locals():
                logger.info(f"  - HTML报告: {html_report_path}")
            
            return True
            
        except Exception as e:
            logger.error(f"✗ 流水线执行失败: {str(e)}", exc_info=True)
            return False
    
    def _check_safari_available(self) -> bool:
        """检查Safari浏览器是否可用"""
        try:
            safari_app_exists = Path("/Applications/Safari.app").exists()
            if not safari_app_exists:
                safari_app_exists = Path("~/Applications/Safari.app").expanduser().exists()
            
            if not safari_app_exists:
                return False
            
            from selenium import webdriver
            driver = webdriver.Safari()
            driver.quit()
            return True
        except:
            return False
    
    def _crawl_data(self) -> Dict[str, List[float]]:
        """实际数据爬取"""
        logger.info("尝试使用真实数据爬取...")
        
        if not self._check_safari_available():
            logger.warning("Safari浏览器不可用，使用模拟数据")
            return self._generate_mock_data()
        
        try:
            from main import step1_crawl
            step1_crawl()
            
            today = get_today_str()
            input_file = get_filename(CONFIG["data_dir"], "input", today)
            
            if input_file.exists():
                import pandas as pd
                df = pd.read_csv(input_file)
                crawled_data = {}
                for col in df.columns:
                    if col not in ['date', 'time']:
                        try:
                            prices = df.iloc[-1][col]
                            if isinstance(prices, str):
                                import ast
                                prices = ast.literal_eval(prices)
                            if prices:
                                crawled_data[col] = prices
                        except:
                            pass
                if crawled_data:
                    logger.info(f"成功爬取 {len(crawled_data)} 个CPU型号的数据")
                    return crawled_data
            
            logger.warning("数据爬取成功但读取失败，使用模拟数据")
            return self._generate_mock_data()
            
        except Exception as e:
            logger.warning(f"数据爬取失败: {e}，使用模拟数据")
            return self._generate_mock_data()


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="CPU价格数据完整处理流水线")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="强制使用模拟数据"
    )
    parser.add_argument(
        "--real",
        action="store_true",
        help="强制使用真实数据爬取"
    )
    
    args = parser.parse_args()
    
    use_mock = None
    if args.mock:
        use_mock = True
    elif args.real:
        use_mock = False
    
    pipeline = CPUDataPipeline()
    success = pipeline.run(use_mock=use_mock)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
