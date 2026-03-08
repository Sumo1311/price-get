import pandas as pd
import numpy as np
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, asdict
import warnings

warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


@dataclass
class ProcessingConfig:
    """数据处理配置"""
    min_price: float = 5.0
    max_price: float = 10000.0
    iqr_multiplier: float = 1.5
    std_multiplier: float = 2.0
    edge_threshold: float = 0.9
    min_valid_samples: int = 3
    price_bins: List[float] = None
    enable_logging: bool = True
    
    def __post_init__(self):
        if self.price_bins is None:
            self.price_bins = [0, 50, 100, 200, 300, 500, 800, 1000, 2000, 5000, 10000]


@dataclass
class OutlierRecord:
    """异常值记录"""
    value: float
    method: str
    reason: str
    is_edge: bool = False


@dataclass
class ProcessingStats:
    """处理统计信息"""
    cpu_model: str
    total_samples: int = 0
    valid_samples: int = 0
    removed_count: int = 0
    removed_ratio: float = 0.0
    iqr_removed: int = 0
    std_removed: int = 0
    rule_removed: int = 0
    edge_marked: int = 0
    mean_price: float = 0.0
    median_price: float = 0.0
    min_price: float = 0.0
    max_price: float = 0.0
    std_price: float = 0.0
    price_distribution: Dict[str, int] = None
    outliers: List[OutlierRecord] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.price_distribution is None:
            self.price_distribution = {}
        if self.outliers is None:
            self.outliers = []
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


class PriceDataProcessor:
    """价格数据处理器"""
    
    def __init__(self, config: Optional[ProcessingConfig] = None, log_dir: Optional[Path] = None):
        self.config = config or ProcessingConfig()
        self.log_dir = log_dir or Path("logs")
        self.log_dir.mkdir(exist_ok=True)
        self.processing_logs: List[ProcessingStats] = []
        
    def _rule_based_filter(self, prices: np.ndarray) -> Tuple[np.ndarray, List[OutlierRecord]]:
        """基于规则的过滤"""
        mask = (prices >= self.config.min_price) & (prices <= self.config.max_price)
        outliers = []
        
        for i, price in enumerate(prices):
            if not mask[i]:
                reason = "低于最低价格" if price < self.config.min_price else "高于最高价格"
                outliers.append(OutlierRecord(
                    value=float(price),
                    method="rule",
                    reason=reason
                ))
        
        return prices[mask], outliers
    
    def _iqr_filter(self, prices: np.ndarray) -> Tuple[np.ndarray, List[OutlierRecord]]:
        """IQR方法过滤"""
        if len(prices) < self.config.min_valid_samples:
            return prices, []
        
        q1 = np.percentile(prices, 25)
        q3 = np.percentile(prices, 75)
        iqr = q3 - q1
        
        lower_bound = q1 - self.config.iqr_multiplier * iqr
        upper_bound = q3 + self.config.iqr_multiplier * iqr
        
        mask = (prices >= lower_bound) & (prices <= upper_bound)
        outliers = []
        
        edge_lower = q1 - self.config.iqr_multiplier * iqr * self.config.edge_threshold
        edge_upper = q3 + self.config.iqr_multiplier * iqr * self.config.edge_threshold
        
        for i, price in enumerate(prices):
            if not mask[i]:
                is_edge = (price >= edge_lower) and (price <= edge_upper)
                reason = f"IQR下限: {lower_bound:.2f}" if price < lower_bound else f"IQR上限: {upper_bound:.2f}"
                outliers.append(OutlierRecord(
                    value=float(price),
                    method="iqr",
                    reason=reason,
                    is_edge=is_edge
                ))
        
        return prices[mask], outliers
    
    def _std_filter(self, prices: np.ndarray) -> Tuple[np.ndarray, List[OutlierRecord]]:
        """标准差方法过滤"""
        if len(prices) < self.config.min_valid_samples:
            return prices, []
        
        mean = np.mean(prices)
        std = np.std(prices)
        
        lower_bound = mean - self.config.std_multiplier * std
        upper_bound = mean + self.config.std_multiplier * std
        
        mask = (prices >= lower_bound) & (prices <= upper_bound)
        outliers = []
        
        edge_lower = mean - self.config.std_multiplier * std * self.config.edge_threshold
        edge_upper = mean + self.config.std_multiplier * std * self.config.edge_threshold
        
        for i, price in enumerate(prices):
            if not mask[i]:
                is_edge = (price >= edge_lower) and (price <= edge_upper)
                reason = f"均值-标准差: {lower_bound:.2f}" if price < lower_bound else f"均值+标准差: {upper_bound:.2f}"
                outliers.append(OutlierRecord(
                    value=float(price),
                    method="std",
                    reason=reason,
                    is_edge=is_edge
                ))
        
        return prices[mask], outliers
    
    def _calculate_statistics(self, prices: np.ndarray) -> Dict[str, Any]:
        """计算统计指标"""
        if len(prices) == 0:
            return {}
        
        stats = {
            "mean": float(np.mean(prices)),
            "median": float(np.median(prices)),
            "min": float(np.min(prices)),
            "max": float(np.max(prices)),
            "std": float(np.std(prices)),
            "count": len(prices)
        }
        
        return stats
    
    def _calculate_price_distribution(self, prices: np.ndarray) -> Dict[str, int]:
        """计算价格分布"""
        distribution = {}
        bins = self.config.price_bins
        
        for i in range(len(bins) - 1):
            bin_label = f"{bins[i]}-{bins[i+1]}"
            count = len(prices[(prices >= bins[i]) & (prices < bins[i+1])])
            distribution[bin_label] = count
        
        return distribution
    
    def process_cpu_prices(self, cpu_model: str, prices: List[float], 
                          methods: List[str] = ["rule", "iqr"]) -> Tuple[List[float], ProcessingStats]:
        """
        处理单个CPU型号的价格数据
        
        Args:
            cpu_model: CPU型号
            prices: 原始价格列表
            methods: 使用的过滤方法，可选: rule, iqr, std
            
        Returns:
            (清洗后的价格列表, 处理统计信息)
        """
        stats = ProcessingStats(cpu_model=cpu_model, total_samples=len(prices))
        
        if len(prices) == 0:
            self.processing_logs.append(stats)
            return [], stats
        
        prices_np = np.array(prices, dtype=np.float64)
        all_outliers = []
        
        current_prices = prices_np.copy()
        
        if "rule" in methods:
            current_prices, outliers = self._rule_based_filter(current_prices)
            all_outliers.extend(outliers)
            stats.rule_removed = len(outliers)
        
        if "iqr" in methods:
            current_prices, outliers = self._iqr_filter(current_prices)
            all_outliers.extend(outliers)
            stats.iqr_removed = len(outliers)
        
        if "std" in methods:
            current_prices, outliers = self._std_filter(current_prices)
            all_outliers.extend(outliers)
            stats.std_removed = len(outliers)
        
        stats.outliers = all_outliers
        stats.removed_count = len(all_outliers)
        stats.removed_ratio = len(all_outliers) / len(prices) if len(prices) > 0 else 0
        stats.edge_marked = sum(1 for o in all_outliers if o.is_edge)
        
        if len(current_prices) > 0:
            price_stats = self._calculate_statistics(current_prices)
            stats.valid_samples = len(current_prices)
            stats.mean_price = price_stats.get("mean", 0)
            stats.median_price = price_stats.get("median", 0)
            stats.min_price = price_stats.get("min", 0)
            stats.max_price = price_stats.get("max", 0)
            stats.std_price = price_stats.get("std", 0)
            stats.price_distribution = self._calculate_price_distribution(current_prices)
        
        self.processing_logs.append(stats)
        
        if self.config.enable_logging:
            self._save_log(cpu_model, stats)
        
        return current_prices.tolist(), stats
    
    def _save_log(self, cpu_model: str, stats: ProcessingStats):
        """保存处理日志"""
        log_file = self.log_dir / f"processing_log_{datetime.now().strftime('%Y%m%d')}.json"
        
        log_entry = {
            "cpu_model": stats.cpu_model,
            "total_samples": stats.total_samples,
            "valid_samples": stats.valid_samples,
            "removed_count": stats.removed_count,
            "removed_ratio": float(stats.removed_ratio),
            "iqr_removed": stats.iqr_removed,
            "std_removed": stats.std_removed,
            "rule_removed": stats.rule_removed,
            "edge_marked": stats.edge_marked,
            "mean_price": float(stats.mean_price),
            "median_price": float(stats.median_price),
            "min_price": float(stats.min_price),
            "max_price": float(stats.max_price),
            "std_price": float(stats.std_price),
            "price_distribution": stats.price_distribution,
            "outliers": [
                {
                    "value": float(o.value),
                    "method": o.method,
                    "reason": o.reason,
                    "is_edge": bool(o.is_edge)
                } for o in stats.outliers
            ],
            "timestamp": stats.timestamp
        }
        
        if log_file.exists():
            with open(log_file, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        else:
            logs = []
        
        logs.append(log_entry)
        
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
    
    def get_summary_report(self) -> Dict[str, Any]:
        """生成总结报告"""
        if not self.processing_logs:
            return {}
        
        total_samples = sum(s.total_samples for s in self.processing_logs)
        total_valid = sum(s.valid_samples for s in self.processing_logs)
        total_removed = sum(s.removed_count for s in self.processing_logs)
        
        cpu_stats_list = []
        for s in self.processing_logs:
            cpu_stats_list.append({
                "cpu_model": s.cpu_model,
                "total_samples": s.total_samples,
                "valid_samples": s.valid_samples,
                "removed_count": s.removed_count,
                "removed_ratio": float(s.removed_ratio),
                "iqr_removed": s.iqr_removed,
                "std_removed": s.std_removed,
                "rule_removed": s.rule_removed,
                "edge_marked": s.edge_marked,
                "mean_price": float(s.mean_price),
                "median_price": float(s.median_price),
                "min_price": float(s.min_price),
                "max_price": float(s.max_price),
                "std_price": float(s.std_price),
                "price_distribution": s.price_distribution,
                "timestamp": s.timestamp
            })
        
        report = {
            "total_cpus": len(self.processing_logs),
            "total_samples": total_samples,
            "total_valid_samples": total_valid,
            "total_removed_samples": total_removed,
            "overall_removal_ratio": float(total_removed / total_samples) if total_samples > 0 else 0.0,
            "cpu_stats": cpu_stats_list
        }
        
        return report
    
    def export_report(self, output_path: Path):
        """导出报告到文件"""
        report = self.get_summary_report()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"报告已导出至: {output_path}")


class DataQualityEvaluator:
    """数据质量评估器"""
    
    @staticmethod
    def evaluate_accuracy(original: np.ndarray, cleaned: np.ndarray, 
                          expected_outliers: Optional[List[float]] = None) -> Dict[str, float]:
        """评估准确性"""
        if expected_outliers is None:
            return {"accuracy": 1.0}
        
        removed = set(original) - set(cleaned)
        expected = set(expected_outliers)
        
        true_positives = len(removed & expected)
        false_positives = len(removed - expected)
        false_negatives = len(expected - removed)
        
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        
        return {
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "accuracy": (true_positives + (len(original) - len(expected) - false_positives)) / len(original)
        }
    
    @staticmethod
    def evaluate_consistency(df: pd.DataFrame) -> Dict[str, float]:
        """评估一致性"""
        total_fields = df.size
        numeric_fields = df.select_dtypes(include=[np.number]).size
        
        consistency_rate = numeric_fields / total_fields if total_fields > 0 else 0
        
        return {
            "consistency_rate": consistency_rate,
            "is_consistent": consistency_rate >= 0.99
        }
    
    @staticmethod
    def evaluate_completeness(df: pd.DataFrame) -> Dict[str, float]:
        """评估完整性"""
        total_cells = df.size
        non_null_cells = df.notna().sum().sum()
        
        completeness_rate = non_null_cells / total_cells if total_cells > 0 else 0
        
        return {
            "completeness_rate": completeness_rate,
            "is_complete": completeness_rate >= 0.95
        }
    
    @staticmethod
    def evaluate_all(df: pd.DataFrame) -> Dict[str, Any]:
        """综合评估"""
        consistency = DataQualityEvaluator.evaluate_consistency(df)
        completeness = DataQualityEvaluator.evaluate_completeness(df)
        
        return {
            "consistency": consistency,
            "completeness": completeness,
            "overall_score": (consistency["consistency_rate"] + completeness["completeness_rate"]) / 2,
            "meets_requirements": consistency["is_consistent"] and completeness["is_complete"]
        }
