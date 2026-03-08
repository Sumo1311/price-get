#!/usr/bin/env python3
"""
CPU价格数据优化与净化方案 - 示例使用脚本

演示如何使用数据处理、可视化和质量评估模块
"""

import sys
import logging
from pathlib import Path
import numpy as np

from data_processor import PriceDataProcessor, ProcessingConfig, DataQualityEvaluator
from data_visualizer import PriceDataVisualizer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def generate_sample_data():
    """生成模拟的CPU价格数据用于演示"""
    sample_data = {
        "i7-8700K": [
            480, 495, 500, 510, 520, 525, 530, 540, 550, 560,
            1, 5, 999, 9999,
            500, 515, 520, 530, 540, 550
        ],
        "i5-8400": [
            260, 270, 275, 280, 285, 290, 295, 300, 305, 310,
            0, 3, 888, 8888,
            270, 280, 290, 300, 310, 320
        ],
        "i3-8100": [
            120, 125, 130, 135, 140, 145, 150, 155, 160, 165,
            2, 6, 777, 7777,
            125, 135, 145, 155, 165, 175
        ]
    }
    return sample_data


def main():
    logger.info("=" * 60)
    logger.info("CPU价格数据优化与净化方案 - 示例演示")
    logger.info("=" * 60)
    
    sample_data = generate_sample_data()
    
    config = ProcessingConfig(
        min_price=10.0,
        max_price=2000.0,
        iqr_multiplier=1.5,
        std_multiplier=2.0
    )
    
    processor = PriceDataProcessor(config=config, log_dir=Path("logs"))
    visualizer = PriceDataVisualizer(output_dir=Path("visualizations"))
    
    all_stats = []
    visualizations = {}
    
    logger.info("\n" + "=" * 60)
    logger.info("1. 价格数据清洗与异常值处理")
    logger.info("=" * 60)
    
    for cpu_model, prices in sample_data.items():
        logger.info(f"\n处理: {cpu_model}")
        logger.info(f"原始数据: {prices}")
        
        cleaned_prices, stats = processor.process_cpu_prices(
            cpu_model=cpu_model,
            prices=prices,
            methods=["rule", "iqr"]
        )
        
        logger.info(f"清洗后数据: {cleaned_prices}")
        logger.info(f"总样本: {stats.total_samples}, 有效样本: {stats.valid_samples}")
        logger.info(f"移除异常值: {stats.removed_count} ({stats.removed_ratio*100:.1f}%)")
        logger.info(f"均值: {stats.mean_price:.2f}, 中位数: {stats.median_price:.2f}")
        logger.info(f"最低价: {stats.min_price:.2f}, 最高价: {stats.max_price:.2f}")
        
        all_stats.append(stats)
        
        try:
            dist_path = visualizer.plot_price_distribution(
                original_prices=prices,
                cleaned_prices=cleaned_prices,
                cpu_model=cpu_model
            )
            visualizations[f"{cpu_model} 价格分布"] = dist_path
            
            box_path = visualizer.plot_boxplot(
                original_prices=prices,
                cleaned_prices=cleaned_prices,
                cpu_model=cpu_model
            )
            visualizations[f"{cpu_model} 箱线图"] = box_path
            
            outliers = [o.value for o in stats.outliers]
            scatter_path = visualizer.plot_outlier_scatter(
                original_prices=prices,
                outliers=outliers,
                cpu_model=cpu_model
            )
            visualizations[f"{cpu_model} 异常值散点图"] = scatter_path
        except Exception as e:
            logger.warning(f"可视化生成失败: {e}")
    
    logger.info("\n" + "=" * 60)
    logger.info("2. 数据统计指标输出")
    logger.info("=" * 60)
    
    report = processor.get_summary_report()
    logger.info(f"总CPU型号数: {report['total_cpus']}")
    logger.info(f"总样本数: {report['total_samples']}")
    logger.info(f"总有效样本: {report['total_valid_samples']}")
    logger.info(f"总移除样本: {report['total_removed_samples']}")
    logger.info(f"总体移除率: {report['overall_removal_ratio']*100:.1f}%")
    
    report_path = Path("reports") / "processing_report.json"
    report_path.parent.mkdir(exist_ok=True)
    processor.export_report(report_path)
    
    try:
        if all_stats:
            stats_compare_path = visualizer.plot_stats_comparison(all_stats)
            visualizations["统计指标对比"] = stats_compare_path
    except Exception as e:
        logger.warning(f"统计对比图生成失败: {e}")
    
    logger.info("\n" + "=" * 60)
    logger.info("3. 数据质量评估")
    logger.info("=" * 60)
    
    try:
        import pandas as pd
        
        df = pd.DataFrame({
            "i7-8700K": sample_data["i7-8700K"] + [np.nan] * 5,
            "i5-8400": sample_data["i5-8400"] + [np.nan] * 5,
            "i3-8100": sample_data["i3-8100"] + [np.nan] * 5
        })
        
        quality_report = DataQualityEvaluator.evaluate_all(df)
        logger.info(f"一致性: {quality_report['consistency']['consistency_rate']*100:.1f}%")
        logger.info(f"完整性: {quality_report['completeness']['completeness_rate']*100:.1f}%")
        logger.info(f"总体得分: {quality_report['overall_score']*100:.1f}%")
        logger.info(f"满足要求: {quality_report['meets_requirements']}")
    except Exception as e:
        logger.warning(f"质量评估失败: {e}")
    
    logger.info("\n" + "=" * 60)
    logger.info("4. 生成HTML可视化报告")
    logger.info("=" * 60)
    
    try:
        html_report_path = visualizer.generate_html_report(
            stats_list=all_stats,
            visualizations=visualizations
        )
        logger.info(f"HTML报告已生成: {html_report_path}")
    except Exception as e:
        logger.warning(f"HTML报告生成失败: {e}")
    
    logger.info("\n" + "=" * 60)
    logger.info("示例演示完成！")
    logger.info("=" * 60)
    logger.info("\n生成的文件:")
    logger.info("- 处理日志: logs/processing_log_*.json")
    logger.info("- 处理报告: reports/processing_report.json")
    logger.info("- 可视化图表: visualizations/*.png")
    logger.info("- HTML报告: visualizations/visualization_report.html")


if __name__ == "__main__":
    main()
