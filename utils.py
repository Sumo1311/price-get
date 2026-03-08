from datetime import date
from pathlib import Path


def get_today_str():
    return date.today().strftime("%Y-%m-%d")


def get_filename(base_dir: Path, suffix: str, today: str = None):
    if today is None:
        today = get_today_str()
    return base_dir / f"{today}_{suffix}.csv"


def load_price_benchmark(method_path: Path):
    import pandas as pd
    method_df = pd.read_csv(method_path, header=None, names=['model', 'standard_price'])
    method_df['standard_price'] = pd.to_numeric(method_df['standard_price'], errors='coerce')
    return method_df.dropna().set_index('model')['standard_price'].to_dict()
