import os
from pathlib import Path
from typing import List
from dataclasses import dataclass, field

@dataclass
class PathConfig:
    """路径配置"""
    project_root: Path = field(default_factory=lambda: Path(__file__).parent)
    cookies_path: str = "cookies.json"
    data_dir: str = "data"
    ana_dir: str = "ana"
    result_dir: str = "result"
    method_csv: str = "method.csv"
    
    def get_data_path(self, filename: str) -> str:
        """获取data目录下的文件路径"""
        return str(self.project_root / self.data_dir / filename)
    
    def get_ana_path(self, filename: str) -> str:
        """获取ana目录下的文件路径"""
        return str(self.project_root / self.ana_dir / filename)
    
    def get_result_path(self, filename: str) -> str:
        """获取result目录下的文件路径"""
        return str(self.project_root / self.result_dir / filename)

@dataclass
class CrawlerConfig:
    """爬虫配置"""
    cookies_path: str = "cookies.json"
    price_css_selector: str = "span[class^='number--']"
    scroll_times: int = 3
    headless_mode: bool = False
    base_url: str = "https://www.goofish.com"
    
    cpus: List[str] = field(default_factory=lambda: [
        "i7-920", "i7-930", "i7-950", "i7-960", "i7-980X", "i5-750", "i5-760",
        "i3-530", "i3-540"
    ])

@dataclass
class AnalysisConfig:
    """数据分析配置"""
    iqr_multiplier: float = 1.5
    dbscan_eps: float = 0.5
    dbscan_min_samples: int = 5
    price_variance_threshold: float = 0.8
    min_count_threshold: int = 5

@dataclass
class Config:
    """统一配置类"""
    path: PathConfig = field(default_factory=PathConfig)
    crawler: CrawlerConfig = field(default_factory=CrawlerConfig)
    analysis: AnalysisConfig = field(default_factory=AnalysisConfig)
    
    def __post_init__(self):
        """支持环境变量覆盖"""
        if os.getenv("HEADLESS_MODE"):
            self.crawler.headless_mode = os.getenv("HEADLESS_MODE").lower() == "true"
        if os.getenv("SCROLL_TIMES"):
            self.crawler.scroll_times = int(os.getenv("SCROLL_TIMES"))
        if os.getenv("DATA_DIR"):
            self.path.data_dir = os.getenv("DATA_DIR")
        if os.getenv("COOKIES_PATH"):
            self.crawler.cookies_path = os.getenv("COOKIES_PATH")

config = Config()

# 兼容main.py的配置结构
BASE_DIR = config.path.project_root
CPUS = config.crawler.cpus

CONFIG = {
    "cookies_path": BASE_DIR / config.crawler.cookies_path,
    "data_dir": BASE_DIR / config.path.data_dir,
    "ana_dir": BASE_DIR / config.path.ana_dir,
    "result_dir": BASE_DIR / config.path.result_dir,
    "method_path": BASE_DIR / config.path.method_csv,
    "crawl": {
        "browser": "safari",
        "base_url": config.crawler.base_url,
        "headless_mode": config.crawler.headless_mode,
        "scroll_times": config.crawler.scroll_times,
        "price_css_selector": config.crawler.price_css_selector
    },
    "price_filter": {
        "benchmark_offset": 20
    },
    "iqr": {
        "multiplier": config.analysis.iqr_multiplier
    },
    "dbscan": {
        "min_samples_factor": 0.5,
        "min_data_size": 20,
        "quantile_threshold": 0.9,
        "max_eps_ratio": 1.5
    }
}

