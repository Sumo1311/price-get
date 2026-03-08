import sys
import argparse
import logging
from pathlib import Path
from datetime import date

from config import CONFIG, CPUS, BASE_DIR
from utils import get_today_str, get_filename, load_price_benchmark

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def step1_crawl():
    import subprocess
    
    browser_type = CONFIG["crawl"]["browser"].lower()
    
    # 检查浏览器是否安装
    has_browser = False
    if browser_type == "safari":
        try:
            # 检查Safari.app是否存在
            safari_app_exists = Path("/Applications/Safari.app").exists()
            if not safari_app_exists:
                # 也检查用户应用目录
                safari_app_exists = Path("~/Applications/Safari.app").expanduser().exists()
            
            if safari_app_exists:
                has_browser = True
            else:
                has_browser = False
        except:
            has_browser = False
    elif browser_type == "chrome":
        try:
            subprocess.run(["which", "google-chrome"], capture_output=True, check=True)
            has_browser = True
        except:
            try:
                subprocess.run(["which", "chromium"], capture_output=True, check=True)
                has_browser = True
            except:
                has_browser = False
    elif browser_type == "firefox":
        try:
            subprocess.run(["which", "firefox"], capture_output=True, check=True)
            has_browser = True
        except:
            has_browser = False
    
    if not has_browser:
        logger.warning(f"未检测到{browser_type.capitalize()}浏览器，跳过数据采集步骤")
        logger.warning(f"请安装{browser_type.capitalize()}浏览器后再运行数据采集")
        return
    
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    import time
    import json
    import random
    import pandas as pd
    from fake_useragent import UserAgent

    def save_cookies(driver):
        driver.get(CONFIG["crawl"]["base_url"])
        with open(CONFIG["cookies_path"], 'w') as f:
            json.dump(driver.get_cookies(), f)
        logger.info(f"[Cookies] 已保存至 {CONFIG['cookies_path']}")

    def load_cookies(driver):
        if not CONFIG["cookies_path"].exists():
            return False

        driver.get(CONFIG["crawl"]["base_url"])
        time.sleep(2)

        with open(CONFIG["cookies_path"], 'r') as f:
            cookies = json.load(f)

        for cookie in cookies:
            if 'domain' in cookie and cookie['domain'].startswith('.'):
                cookie['domain'] = cookie['domain'][1:]
            try:
                driver.add_cookie(cookie)
            except Exception as e:
                logger.info(f"跳过无效Cookie: {cookie.get('name')}, 原因: {str(e)}")
        logger.info("[Cookies] 加载完成")
        return True

    def init_browser():
        ua = UserAgent()
        driver = None
        
        if browser_type == "safari":
            driver = webdriver.Safari()
        elif browser_type == "chrome":
            options = webdriver.ChromeOptions()
            options.add_argument(f"user-agent={ua.random}")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_argument("--ignore-certificate-errors")

            if CONFIG["crawl"]["headless_mode"]:
                options.add_argument("--headless=new")
                options.add_argument("--disable-gpu")
                options.add_argument("--no-sandbox")

            driver = webdriver.Chrome(options=options)

            driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                "source": """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                """
            })
        elif browser_type == "firefox":
            options = webdriver.FirefoxOptions()
            options.add_argument(f"user-agent={ua.random}")
            if CONFIG["crawl"]["headless_mode"]:
                options.add_argument("--headless")
            driver = webdriver.Firefox(options=options)
        
        return driver

    def scroll_to_bottom(driver):
        current_height = 0
        for _ in range(CONFIG["crawl"]["scroll_times"]):
            scroll_pixels = random.randint(800, 1200)
            new_height = current_height + scroll_pixels
            driver.execute_script(f"window.scrollTo(0, {new_height});")
            current_height = new_height

            time.sleep(random.uniform(1.5, 3.5))

            try:
                WebDriverWait(driver, 5).until(
                    lambda d: d.execute_script("return document.body.scrollHeight") > current_height
                )
            except:
                pass

    def get_prices(driver):
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, CONFIG["crawl"]["price_css_selector"]))
            )
            elements = driver.find_elements(By.CSS_SELECTOR, CONFIG["crawl"]["price_css_selector"])
            return [e.text for e in elements if e.text.strip()]
        except Exception as e:
            logger.error(f"[错误] 价格获取失败: {str(e)}")
            return []

    driver = init_browser()
    try:
        if not CONFIG["cookies_path"].exists():
            driver.get(CONFIG["crawl"]["base_url"])
            input("请手动登录后按回车保存Cookies...")
            save_cookies(driver)
        else:
            driver.get(CONFIG["crawl"]["base_url"])
            load_cookies(driver)

        today = get_today_str()
        result = {
            "date": today,
            "time": pd.Timestamp.now().strftime("%H:%M:%S")
        }

        for cpu in CPUS:
            target_url = f"{CONFIG['crawl']['base_url']}/search?q={cpu}"
            driver.get(target_url)
            logger.info(f"当前页面标题（{cpu}）: {driver.title}")

            all_prices = []
            for attempt in range(2):
                scroll_to_bottom(driver)
                prices = get_prices(driver)
                if prices:
                    all_prices.extend(prices)
                    break
                elif attempt == 0:
                    logger.info(f"[重试] {cpu} 首次获取失败，尝试重新加载...")
                    driver.refresh()
                    time.sleep(3)

            if all_prices:
                try:
                    clean_prices = [float(p.replace("¥", "").strip()) for p in all_prices]
                    # 只保留前10个价格
                    clean_prices = clean_prices[:10]
                    result[cpu] = clean_prices
                except ValueError:
                    logger.error(f"[错误] {cpu} 价格格式异常: {all_prices}")
                    result[cpu] = None
            else:
                result[cpu] = None
                logger.warning(f"[警告] {cpu} 未获取到价格")

        filename = get_filename(CONFIG["data_dir"], "input", today)
        df = pd.DataFrame([result]).reindex(columns=["date", "time"] + CPUS)
        df.to_csv(filename, mode='a', header=not filename.exists(), index=False)
        logger.info("数据保存完成，最新记录：")
        logger.info(df)

    except Exception as e:
        logger.error(f"[主流程异常] {str(e)}")
    finally:
        driver.quit()
        logger.info("浏览器已关闭")


def step2_process_data():
    import pandas as pd
    from ast import literal_eval
    import re

    today = get_today_str()
    inputname = get_filename(CONFIG["data_dir"], "input", today)
    df = pd.read_csv(inputname)
    df.columns = [re.sub(r'[^\x00-\x7F]', '', col.strip()) for col in df.columns]

    cpu_pattern = r'^i[3579]-\d+[A-Z]*$'
    cpu_columns = [col for col in df.columns if re.match(cpu_pattern, col)]

    if not cpu_columns:
        raise ValueError("未检测到有效的CPU型号列，请确认列名格式类似 'i7-8700K'")

    for col in cpu_columns:
        try:
            df[col] = df[col].apply(lambda x: literal_eval(x) if pd.notna(x) else [])
        except (SyntaxError, ValueError) as e:
            raise ValueError(f"列 '{col}' 包含无效数据: {str(e)}")

    def uniform_length(row):
        max_len = max(len(row[col]) for col in cpu_columns)
        return {
            col: (row[col] + [None]*(max_len - len(row[col])))[:max_len]
            for col in cpu_columns
        }

    original_columns = df.drop(columns=cpu_columns).copy()
    fixed_data = df.apply(uniform_length, axis=1, result_type='expand')

    df = pd.concat([
        original_columns.reset_index(drop=True),
        fixed_data.reset_index(drop=True)
    ], axis=1)

    df = df.explode(cpu_columns, ignore_index=True)
    df = df.iloc[:, 2:]
    df = df.dropna()

    outputname = get_filename(CONFIG["data_dir"], "output", today)
    df.to_csv(outputname, index=False)
    logger.info(f"数据处理完成，已保存至 {outputname}")


def step3_filter_prices():
    import pandas as pd
    import numpy as np

    price_benchmark = load_price_benchmark(CONFIG["method_path"])
    today = get_today_str()
    output_df = pd.read_csv(get_filename(CONFIG["data_dir"], "output", today))

    for model in output_df.columns:
        if model in price_benchmark:
            benchmark = price_benchmark[model]
            output_df[model] = pd.to_numeric(output_df[model], errors='coerce')
            offset = CONFIG["price_filter"]["benchmark_offset"]
            valid_mask = (output_df[model] >= benchmark - offset) & (output_df[model] <= benchmark + offset)
            output_df[model] = output_df[model].where(valid_mask)

            output_df[model] = output_df[model].ffill().bfill()

    empty_cols = output_df.columns[output_df.isnull().all()]
    output_df[empty_cols] = np.nan

    output_df.to_csv(get_filename(CONFIG["data_dir"], "clean_output", today), index=False, na_rep='')
    logger.info("价格过滤完成")


def step4_iqr_clean():
    import pandas as pd
    import numpy as np
    from sklearn.preprocessing import StandardScaler

    def iqr_column_cleaner(df, multiplier=CONFIG["iqr"]["multiplier"]):
        results = []
        cleaned_df = df.copy()

        for col in df.columns:
            if not pd.api.types.is_numeric_dtype(df[col]):
                logger.info(f"Skipping non-numeric column: {col}")
                continue

            data = df[col].values.reshape(-1, 1)
            non_nan_mask = ~np.isnan(data).flatten()

            if np.sum(non_nan_mask) > 0:
                q1 = np.percentile(data[non_nan_mask], 25)
                q3 = np.percentile(data[non_nan_mask], 75)
                iqr = q3 - q1
                lower_bound = q1 - multiplier * iqr
                upper_bound = q3 + multiplier * iqr

                valid_values = data[non_nan_mask]
                is_outlier = (valid_values < lower_bound) | (valid_values > upper_bound)
                noise_count = np.sum(is_outlier)

                outlier_indices = np.where(non_nan_mask)[0][is_outlier.flatten()]
                cleaned_df.loc[outlier_indices, col] = np.nan
            else:
                lower_bound = upper_bound = np.nan
                noise_count = 0

            mean_cleaned = cleaned_df[col].mean()

            cleaned_values = cleaned_df[col].dropna().values
            if len(cleaned_values) > 0:
                scaler = StandardScaler()
                scaled_data = scaler.fit_transform(cleaned_values.reshape(-1, 1))
                normality_score = np.mean(np.abs(scaled_data) < 2)
            else:
                normality_score = np.nan

            results.append({
                'Column': col,
                'Lower_Bound': lower_bound,
                'Upper_Bound': upper_bound,
                'Mean_Cleaned': mean_cleaned,
                'Noise_Count': noise_count,
                'Normality_Score': normality_score
            })

        return pd.DataFrame(results), cleaned_df

    today = get_today_str()
    filename = get_filename(CONFIG["data_dir"], "clean_output", today)
    df = pd.read_csv(filename)

    stats_df, cleaned_df = iqr_column_cleaner(df)

    stats_filename = get_filename(CONFIG["ana_dir"], "iqr_stats", today)
    stats_df.to_csv(stats_filename, index=False)

    cleaned_filename = get_filename(CONFIG["ana_dir"], "iqr", today)
    cleaned_df.to_csv(cleaned_filename, index=False)

    logger.info("IQR清洗完成")


def step5_dbscan():
    import pandas as pd
    import numpy as np
    from sklearn.cluster import DBSCAN
    from sklearn.neighbors import NearestNeighbors
    from sklearn.preprocessing import StandardScaler
    from typing import Dict, Tuple, Optional

    dbscan_config = CONFIG["dbscan"]

    def dynamic_min_samples(n_samples: int) -> int:
        return max(5, int(dbscan_config["min_samples_factor"] * np.log(n_samples + 1)))

    def calculate_eps(data: np.ndarray) -> Optional[float]:
        try:
            n_samples = data.shape[0]
            min_samples = dynamic_min_samples(n_samples)

            neighbors = NearestNeighbors(n_neighbors=min_samples)
            neighbors.fit(data)
            distances, _ = neighbors.kneighbors(data)
            k_distances = np.sort(distances[:, -1])

            eps_auto = k_distances[-1]
            if n_samples >= dbscan_config["min_data_size"]:
                try:
                    gradients = np.gradient(k_distances)
                    second_derivatives = np.gradient(gradients)

                    candidate_indices = np.where(second_derivatives > 0)[0]
                    if len(candidate_indices) > 0:
                        eps_auto = k_distances[candidate_indices[-1]]
                except Exception as e:
                    logger.debug(f"拐点检测失败: {str(e)}，使用备用方法")

            eps_quantile = np.quantile(k_distances, dbscan_config["quantile_threshold"])

            eps = min(eps_auto, eps_quantile, dbscan_config["max_eps_ratio"] * eps_auto)

            if eps <= 0 or eps > np.max(k_distances) * 1.2:
                return np.quantile(k_distances, 0.9)
            return eps
        except Exception as e:
            logger.error(f"EPS计算失败: {str(e)}")
            return None

    def process_column(data: pd.Series) -> Tuple[pd.Series, Dict]:
        col_name = data.name
        original_data = data.copy()
        stats = {
            "error": None,
            "eps": None,
            "noise_ratio": 0.0,
            "n_clusters": 0,
            "cleaned_mean": None,
            "scaled_var": None
        }

        valid_data = data.dropna()
        if len(valid_data) < 5:
            stats["error"] = "insufficient_data"
            return original_data, stats

        try:
            scaler = StandardScaler()
            scaled = scaler.fit_transform(valid_data.values.reshape(-1, 1))

            eps = calculate_eps(scaled)
            if eps is None or eps <= 0:
                stats["error"] = "invalid_eps"
                return original_data, stats

            min_samples = dynamic_min_samples(len(valid_data))

            labels = DBSCAN(eps=eps, min_samples=min_samples).fit_predict(scaled)

            noise_mask = labels == -1
            cleaned_idx = valid_data.index[~noise_mask]

            if len(cleaned_idx) > 1:
                cleaned_scaled = scaled[~noise_mask]
                stats["scaled_var"] = round(float(np.var(cleaned_scaled)), 4)

            cleaned_data = valid_data.copy()
            cleaned_data.iloc[noise_mask] = np.nan

            cleaned_mean = cleaned_data.mean() if not cleaned_data.dropna().empty else None

            stats.update({
                "eps": round(eps, 4),
                "noise_ratio": round(noise_mask.mean(), 4),
                "n_clusters": len(np.unique(labels)) - (1 if -1 in labels else 0),
                "cleaned_mean": round(cleaned_mean, 4) if cleaned_mean else None
            })

            result = original_data.copy()
            result.loc[cleaned_data.index] = cleaned_data
            return result, stats

        except Exception as e:
            logger.error(f"列 {col_name} 处理异常: {str(e)}")
            stats["error"] = "processing_error"
            return original_data, stats

    today = get_today_str()
    input_path = get_filename(CONFIG["ana_dir"], "iqr", today)
    df = pd.read_csv(input_path)
    cleaned_df = pd.DataFrame(index=df.index)
    stats_data = []

    for col in df.columns:
        logger.info(f"正在处理列: {col}")
        cleaned_series, stats = process_column(df[col])
        cleaned_df[col] = cleaned_series
        stats["column"] = col
        stats_data.append(stats)

    cleaned_df.to_csv(get_filename(CONFIG["ana_dir"], "dbscan", today), index=False)
    pd.DataFrame(stats_data).set_index("column").to_csv(
        get_filename(CONFIG["ana_dir"], "dbscan_stats", today)
    )
    logger.info(f"DBSCAN处理完成，有效处理 {len(stats_data)} 列数据")


def step6_generate_result():
    import pandas as pd

    today = get_today_str()
    dbscan_path = get_filename(CONFIG["ana_dir"], "dbscan", today)
    stats_path = get_filename(CONFIG["ana_dir"], "dbscan_stats", today)

    df_dbscan = pd.read_csv(dbscan_path)
    models = df_dbscan.columns.tolist()

    df_stats = pd.read_csv(stats_path).set_index("column")

    results = []
    for model in models:
        data = df_dbscan[model]
        counts = data.value_counts()
        filtered_counts = counts[counts >= 5]

        if not filtered_counts.empty:
            max_count = filtered_counts.max()
            candidates = filtered_counts[filtered_counts == max_count].index
            mode = min(candidates)
            results.append(int(mode))
        else:
            if model in df_stats.index:
                record = df_stats.loc[model]
                if record["scaled_var"] < 0.8:
                    cleaned_mean = record["cleaned_mean"]
                    results.append(int(round(cleaned_mean)))
                else:
                    results.append(None)
            else:
                results.append(None)

    for i in range(len(results)):
        if results[i] is None:
            model = models[i]
            numeric_series = pd.to_numeric(df_dbscan[model], errors='coerce')
            valid_values = numeric_series.dropna()

            if not valid_values.empty:
                min_val = valid_values.min()
                results[i] = int(round(min_val))
            else:
                logger.warning(f"警告: 型号 {model} 无有效数值数据")

    result_df = pd.DataFrame({
        "name": models,
        today: results
    })

    output_path = get_filename(CONFIG["result_dir"], "od", today)
    result_df.to_csv(output_path, index=False)
    logger.info(f"处理完成，结果已保存至：{output_path}")


def step7_append_to_sale():
    import csv

    today = get_today_str()
    input_file = get_filename(CONFIG["result_dir"], "od", today)
    output_file = BASE_DIR / "cpu_sale.csv"

    new_column = []
    with open(input_file, 'r', newline='') as f_in:
        reader = csv.reader(f_in)
        for row in reader:
            new_column.append(row[1] if len(row) >= 2 else '')

    existing_data = []
    try:
        with open(output_file, 'r', newline='') as f_out:
            reader = csv.reader(f_out)
            existing_data = list(reader)
    except FileNotFoundError:
        pass

    max_rows = max(len(existing_data), len(new_column))

    merged_data = []
    for i in range(max_rows):
        row = existing_data[i].copy() if i < len(existing_data) else []
        row.append(new_column[i] if i < len(new_column) else '')
        merged_data.append(row)

    with open(output_file, 'w', newline='') as f_out:
        writer = csv.writer(f_out)
        writer.writerows(merged_data)


def step8_format_output():
    import pandas as pd

    today = get_today_str()
    input_file = get_filename(CONFIG["data_dir"], "output", today)
    df = pd.read_csv(input_file, dtype=str, keep_default_na=False)

    total_rows = len(df)
    error_count = 0

    df.iloc[:, 0] = df.iloc[:, 0].astype(str)

    for col in df.columns[1:]:
        converted = pd.to_numeric(df[col], errors='coerce')
        error_count += converted.isna().sum()
        df[col] = converted.fillna(0).astype('int64')

    logger.info(f"CSV文件总行数：{total_rows}")
    logger.info(f"格式错误字段数：{error_count}")

    df.to_csv(input_file, index=False)


def step9_check_csv():
    import pandas as pd

    input_file = Path("cpu_sale.csv")
    output_file = Path("cpu_sale.csv")

    df = pd.read_csv(input_file, na_values=['', 'NA', 'N/A', 'NaN', 'null'])

    first_col = df.columns[0]
    if df[first_col].dtype != 'object':
        logger.warning(f"警告: 第一列 '{first_col}' 不是文本格式 (当前类型: {df[first_col].dtype})")
    else:
        logger.info(f"第一列 '{first_col}' 是文本格式")

    empty_records = []
    for col in df.columns[1:]:
        null_rows = df[df[col].isna()]
        if not null_rows.empty:
            for idx, row in null_rows.iterrows():
                empty_records.append({
                    "行名称": row[first_col],
                    "列名称": col,
                    "行号": idx + 2
                })

    if empty_records:
        logger.info("\n发现空值:")
        for record in empty_records:
            logger.info(f"行 '{record['行名称']}' (第{record['行号']}行), 列 '{record['列名称']}'")
    else:
        logger.info("\n所有数据列均无空值")

    empty_columns = df.columns[df.isna().all()].tolist()
    df_cleaned = df.drop(columns=empty_columns)

    if empty_columns:
        logger.info(f"\n删除全空列: {', '.join(empty_columns)}")
    else:
        logger.info("\n未发现需要删除的全空列")

    df_cleaned.to_csv(output_file, index=False)
    logger.info(f"\n处理后的文件已保存至: {output_file}")


def main():
    parser = argparse.ArgumentParser(description="CPU价格采集与分析系统")
    parser.add_argument(
        "step",
        nargs="?",
        default="all",
        help="要执行的步骤: 1-9 或 all (默认: all)"
    )

    args = parser.parse_args()

    steps = {
        "1": ("数据采集", step1_crawl),
        "2": ("数据处理", step2_process_data),
        "3": ("价格过滤", step3_filter_prices),
        "4": ("IQR清洗", step4_iqr_clean),
        "5": ("DBSCAN聚类", step5_dbscan),
        "6": ("生成结果", step6_generate_result),
        "7": ("追加到销售数据", step7_append_to_sale),
        "8": ("格式化输出", step8_format_output),
        "9": ("检查CSV", step9_check_csv),
    }

    if args.step == "all":
        logger.info("开始执行所有步骤...")
        failed_steps = []
        for num, (name, func) in steps.items():
            logger.info(f"\n===== 步骤 {num}: {name} =====")
            try:
                func()
            except Exception as e:
                logger.error(f"步骤 {num} 执行失败: {str(e)}")
                failed_steps.append(num)
        
        if failed_steps:
            logger.warning(f"执行完成，但有 {len(failed_steps)} 个步骤失败: {', '.join(failed_steps)}")
        else:
            logger.info("\n所有步骤执行完成！")
    elif args.step in steps:
        name, func = steps[args.step]
        logger.info(f"执行步骤 {args.step}: {name}")
        try:
            func()
        except Exception as e:
            logger.error(f"步骤 {args.step} 执行失败: {str(e)}")
            sys.exit(1)
    else:
        logger.error(f"无效的步骤: {args.step}")
        logger.info("可用步骤: 1-9 或 all")
        sys.exit(1)


if __name__ == "__main__":
    main()
