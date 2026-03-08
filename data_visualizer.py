import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import logging
from data_processor import ProcessingStats

logger = logging.getLogger(__name__)

plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.grid'] = True
plt.rcParams['grid.alpha'] = 0.3


class PriceDataVisualizer:
    """价格数据可视化器"""
    
    def __init__(self, output_dir: Optional[Path] = None):
        self.output_dir = output_dir or Path("visualizations")
        self.output_dir.mkdir(exist_ok=True)
        
    def plot_price_distribution(self, original_prices: List[float], 
                                cleaned_prices: List[float], 
                                cpu_model: str,
                                save_path: Optional[Path] = None) -> Path:
        """
        绘制价格分布对比图（直方图）
        
        Args:
            original_prices: 原始价格列表
            cleaned_prices: 清洗后价格列表
            cpu_model: CPU型号
            save_path: 保存路径
            
        Returns:
            保存的文件路径
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        
        if original_prices:
            ax1.hist(original_prices, bins=20, alpha=0.7, color='blue', edgecolor='black')
            ax1.set_title(f'原始价格分布 - {cpu_model}', fontsize=12)
            ax1.set_xlabel('价格')
            ax1.set_ylabel('频数')
            ax1.axvline(np.mean(original_prices), color='red', linestyle='--', 
                        label=f'均值: {np.mean(original_prices):.2f}')
            ax1.legend()
        
        if cleaned_prices:
            ax2.hist(cleaned_prices, bins=20, alpha=0.7, color='green', edgecolor='black')
            ax2.set_title(f'清洗后价格分布 - {cpu_model}', fontsize=12)
            ax2.set_xlabel('价格')
            ax2.set_ylabel('频数')
            ax2.axvline(np.mean(cleaned_prices), color='red', linestyle='--',
                        label=f'均值: {np.mean(cleaned_prices):.2f}')
            ax2.legend()
        
        plt.tight_layout()
        
        if save_path is None:
            save_path = self.output_dir / f"{cpu_model}_distribution.png"
        
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"价格分布图已保存至: {save_path}")
        return save_path
    
    def plot_boxplot(self, original_prices: List[float],
                    cleaned_prices: List[float],
                    cpu_model: str,
                    save_path: Optional[Path] = None) -> Path:
        """
        绘制箱线图对比
        
        Args:
            original_prices: 原始价格列表
            cleaned_prices: 清洗后价格列表
            cpu_model: CPU型号
            save_path: 保存路径
            
        Returns:
            保存的文件路径
        """
        fig, ax = plt.subplots(figsize=(8, 6))
        
        data = []
        labels = []
        
        if original_prices:
            data.append(original_prices)
            labels.append(f'原始数据\n(n={len(original_prices)})')
        
        if cleaned_prices:
            data.append(cleaned_prices)
            labels.append(f'清洗后数据\n(n={len(cleaned_prices)})')
        
        if data:
            bp = ax.boxplot(data, labels=labels, patch_artist=True)
            
            colors = ['#FF9999', '#99FF99']
            for patch, color in zip(bp['boxes'], colors):
                patch.set_facecolor(color)
            
            ax.set_title(f'价格箱线图对比 - {cpu_model}', fontsize=14)
            ax.set_ylabel('价格')
            ax.grid(True, alpha=0.3)
        
        if save_path is None:
            save_path = self.output_dir / f"{cpu_model}_boxplot.png"
        
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"箱线图已保存至: {save_path}")
        return save_path
    
    def plot_outlier_scatter(self, original_prices: List[float],
                            outliers: List[float],
                            cpu_model: str,
                            save_path: Optional[Path] = None) -> Path:
        """
        绘制异常值散点图
        
        Args:
            original_prices: 原始价格列表
            outliers: 异常值列表
            cpu_model: CPU型号
            save_path: 保存路径
            
        Returns:
            保存的文件路径
        """
        fig, ax = plt.subplots(figsize=(10, 6))
        
        x_original = np.arange(len(original_prices))
        ax.scatter(x_original, original_prices, c='blue', alpha=0.6, label='正常值', s=50)
        
        if outliers:
            outlier_set = set(outliers)
            outlier_indices = [i for i, p in enumerate(original_prices) if p in outlier_set]
            outlier_values = [original_prices[i] for i in outlier_indices]
            ax.scatter(outlier_indices, outlier_values, c='red', alpha=0.8, 
                        label='异常值', s=80, marker='X')
        
        ax.set_title(f'异常值散点图 - {cpu_model}', fontsize=14)
        ax.set_xlabel('样本索引')
        ax.set_ylabel('价格')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        if save_path is None:
            save_path = self.output_dir / f"{cpu_model}_outliers.png"
        
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"异常值散点图已保存至: {save_path}")
        return save_path
    
    def plot_stats_comparison(self, stats_list: List[ProcessingStats],
                             save_path: Optional[Path] = None) -> Path:
        """
        绘制多个CPU的统计指标对比图
        
        Args:
            stats_list: 处理统计信息列表
            save_path: 保存路径
            
        Returns:
            保存的文件路径
        """
        if not stats_list:
            return None
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        cpu_models = [s.cpu_model for s in stats_list]
        
        mean_prices = [s.mean_price for s in stats_list]
        median_prices = [s.median_price for s in stats_list]
        min_prices = [s.min_price for s in stats_list]
        max_prices = [s.max_price for s in stats_list]
        
        x = np.arange(len(cpu_models))
        width = 0.35
        
        ax1 = axes[0, 0]
        ax1.bar(x - width/2, mean_prices, width, label='均值', alpha=0.8)
        ax1.bar(x + width/2, median_prices, width, label='中位数', alpha=0.8)
        ax1.set_title('均值 vs 中位数对比', fontsize=12)
        ax1.set_ylabel('价格')
        ax1.set_xticks(x)
        ax1.set_xticklabels(cpu_models, rotation=45, ha='right')
        ax1.legend()
        ax1.grid(True, alpha=0.3, axis='y')
        
        ax2 = axes[0, 1]
        ax2.bar(x - width/2, min_prices, width, label='最低价', alpha=0.8)
        ax2.bar(x + width/2, max_prices, width, label='最高价', alpha=0.8)
        ax2.set_title('最低价 vs 最高价对比', fontsize=12)
        ax2.set_ylabel('价格')
        ax2.set_xticks(x)
        ax2.set_xticklabels(cpu_models, rotation=45, ha='right')
        ax2.legend()
        ax2.grid(True, alpha=0.3, axis='y')
        
        ax3 = axes[1, 0]
        removed_ratios = [s.removed_ratio * 100 for s in stats_list]
        ax3.bar(x, removed_ratios, alpha=0.8, color='orange')
        ax3.set_title('异常值移除比例 (%)', fontsize=12)
        ax3.set_ylabel('比例 (%)')
        ax3.set_xticks(x)
        ax3.set_xticklabels(cpu_models, rotation=45, ha='right')
        ax3.grid(True, alpha=0.3, axis='y')
        
        ax4 = axes[1, 1]
        valid_counts = [s.valid_samples for s in stats_list]
        total_counts = [s.total_samples for s in stats_list]
        ax4.bar(x - width/2, total_counts, width, label='总样本', alpha=0.8)
        ax4.bar(x + width/2, valid_counts, width, label='有效样本', alpha=0.8)
        ax4.set_title('样本数量对比', fontsize=12)
        ax4.set_ylabel('数量')
        ax4.set_xticks(x)
        ax4.set_xticklabels(cpu_models, rotation=45, ha='right')
        ax4.legend()
        ax4.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        
        if save_path is None:
            save_path = self.output_dir / "stats_comparison.png"
        
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"统计指标对比图已保存至: {save_path}")
        return save_path
    
    def plot_method_comparison(self, cpu_model: str,
                              original: List[float],
                              rule_cleaned: List[float],
                              iqr_cleaned: List[float],
                              std_cleaned: List[float],
                              save_path: Optional[Path] = None) -> Path:
        """
        绘制不同清洗方法的效果对比图
        
        Args:
            cpu_model: CPU型号
            original: 原始数据
            rule_cleaned: 规则法清洗后数据
            iqr_cleaned: IQR法清洗后数据
            std_cleaned: 标准差法清洗后数据
            save_path: 保存路径
            
        Returns:
            保存的文件路径
        """
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        data_list = [original, rule_cleaned, iqr_cleaned, std_cleaned]
        titles = ['原始数据', '规则法', 'IQR法', '标准差法']
        colors = ['blue', 'orange', 'green', 'purple']
        
        for ax, data, title, color in zip(axes.flat, data_list, titles, colors):
            if data:
                ax.hist(data, bins=15, alpha=0.7, color=color, edgecolor='black')
                ax.axvline(np.mean(data), color='red', linestyle='--',
                          label=f'均值: {np.mean(data):.2f}')
                ax.legend()
            ax.set_title(f'{title} - {cpu_model}\n(n={len(data)})', fontsize=11)
            ax.set_xlabel('价格')
            ax.set_ylabel('频数')
            ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path is None:
            save_path = self.output_dir / f"{cpu_model}_method_comparison.png"
        
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"清洗方法对比图已保存至: {save_path}")
        return save_path
    
    def generate_html_report(self, stats_list: List[ProcessingStats],
                           visualizations: Dict[str, Path],
                           save_path: Optional[Path] = None) -> Path:
        """
        生成HTML可视化报告
        
        Args:
            stats_list: 处理统计信息列表
            visualizations: 可视化文件路径字典
            save_path: 保存路径
            
        Returns:
            保存的文件路径
        """
        if save_path is None:
            save_path = self.output_dir / "visualization_report.html"
        
        html_content = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CPU价格数据清洗可视化报告</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
        .container { max-width: 1400px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h1 { color: #333; text-align: center; border-bottom: 3px solid #4CAF50; padding-bottom: 15px; }
        h2 { color: #555; margin-top: 30px; border-left: 5px solid #2196F3; padding-left: 15px; }
        .summary { background-color: #e3f2fd; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        .stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin: 20px 0; }
        .stat-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; }
        .stat-value { font-size: 28px; font-weight: bold; margin: 10px 0; }
        .stat-label { font-size: 14px; opacity: 0.9; }
        .visualization { margin: 30px 0; text-align: center; }
        .visualization img { max-width: 100%; height: auto; border: 1px solid #ddd; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
        th { background-color: #4CAF50; color: white; }
        tr:nth-child(even) { background-color: #f2f2f2; }
        .outlier-list { background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 10px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>CPU价格数据清洗可视化报告</h1>
"""
        
        if stats_list:
            total_cpus = len(stats_list)
            total_samples = sum(s.total_samples for s in stats_list)
            total_valid = sum(s.valid_samples for s in stats_list)
            total_removed = sum(s.removed_count for s in stats_list)
            avg_removal_ratio = total_removed / total_samples * 100 if total_samples > 0 else 0
            
            html_content += f"""
        <div class="summary">
            <h2>处理摘要</h2>
            <div class="stat-grid">
                <div class="stat-card">
                    <div class="stat-value">{total_cpus}</div>
                    <div class="stat-label">CPU型号数</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{total_samples}</div>
                    <div class="stat-label">总样本数</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{total_valid}</div>
                    <div class="stat-label">有效样本数</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{total_removed}</div>
                    <div class="stat-label">移除异常值</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{avg_removal_ratio:.1f}%</div>
                    <div class="stat-label">平均移除率</div>
                </div>
            </div>
        </div>
        
        <h2>详细统计</h2>
        <table>
            <tr>
                <th>CPU型号</th>
                <th>总样本</th>
                <th>有效样本</th>
                <th>均值</th>
                <th>中位数</th>
                <th>最低价</th>
                <th>最高价</th>
                <th>移除数</th>
                <th>移除率</th>
            </tr>
"""
            
            for stats in stats_list:
                removal_ratio = stats.removed_ratio * 100
                html_content += f"""
            <tr>
                <td>{stats.cpu_model}</td>
                <td>{stats.total_samples}</td>
                <td>{stats.valid_samples}</td>
                <td>{stats.mean_price:.2f}</td>
                <td>{stats.median_price:.2f}</td>
                <td>{stats.min_price:.2f}</td>
                <td>{stats.max_price:.2f}</td>
                <td>{stats.removed_count}</td>
                <td>{removal_ratio:.1f}%</td>
            </tr>
"""
            
            html_content += """
        </table>
"""
        
        if visualizations:
            html_content += """
        <h2>可视化图表</h2>
"""
            for name, path in visualizations.items():
                if path.exists():
                    html_content += f"""
        <div class="visualization">
            <h3>{name}</h3>
            <img src="{path.name}" alt="{name}">
        </div>
"""
        
        html_content += """
    </div>
</body>
</html>
"""
        
        with open(save_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"HTML报告已生成至: {save_path}")
        return save_path
