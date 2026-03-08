from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import json
import os
import random
import pandas as pd
from fake_useragent import UserAgent
from datetime import date
from config import config

# ================== 使用统一配置 ==================
COOKIES_PATH = config.crawler.cookies_path
CPUS = config.crawler.cpus
PRICE_CSS_SELECTOR = config.crawler.price_css_selector
SCROLL_TIMES = config.crawler.scroll_times
HEADLESS_MODE = config.crawler.headless_mode
BASE_URL = config.crawler.base_url

# ================== 工具函数 ==================
def save_cookies(driver):
    """保存Cookies到文件"""
    driver.get(BASE_URL)
    cookies_full_path = config.path.project_root / COOKIES_PATH
    with open(cookies_full_path, 'w') as f:
        json.dump(driver.get_cookies(), f)
    print(f"[Cookies] 已保存至 {cookies_full_path}")

def load_cookies(driver):
    """加载Cookies并适配域名"""
    cookies_full_path = config.path.project_root / COOKIES_PATH
    if not os.path.exists(cookies_full_path):
        return False
    
    driver.get(BASE_URL)
    time.sleep(2)
    
    with open(cookies_full_path, 'r') as f:
        cookies = json.load(f)
    
    # 修正Cookie格式
    for cookie in cookies:
        if 'domain' in cookie and cookie['domain'].startswith('.'):
            cookie['domain'] = cookie['domain'][1:]
        try:
            driver.add_cookie(cookie)
        except Exception as e:
            print(f"跳过无效Cookie: {cookie.get('name')}, 原因: {str(e)}")
    print("[Cookies] 加载完成")
    return True

def init_browser():
    """初始化浏览器（绕过检测）"""
    ua = UserAgent()
    options = webdriver.ChromeOptions()
    
    # 反爬配置
    options.add_argument(f"user-agent={ua.random}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_argument("--ignore-certificate-errors")
    
    if HEADLESS_MODE:
        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
    
    driver = webdriver.Chrome(options=options)
    
    # 隐藏自动化特征
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        """
    })
    return driver

# ================== 核心逻辑 ==================
def scroll_to_bottom(driver):
    """模拟人类滚动行为"""
    current_height = 0
    for _ in range(SCROLL_TIMES):
        # 随机滚动距离（800-1200像素）
        scroll_pixels = random.randint(800, 1200)
        new_height = current_height + scroll_pixels
        driver.execute_script(f"window.scrollTo(0, {new_height});")
        current_height = new_height
        
        # 随机等待（1.5-3.5秒）
        time.sleep(random.uniform(1.5, 3.5))
        
        # 动态加载检测（可选）
        try:
            WebDriverWait(driver, 5).until(
                lambda d: d.execute_script("return document.body.scrollHeight") > current_height
            )
        except:
            pass

def get_prices(driver):
    """获取价格数据（带重试机制）"""
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, PRICE_CSS_SELECTOR))
        )
        elements = driver.find_elements(By.CSS_SELECTOR, PRICE_CSS_SELECTOR)
        return [e.text for e in elements if e.text.strip()]
    except Exception as e:
        print(f"[错误] 价格获取失败: {str(e)}")
        return []

# ================== 主流程 ==================
def main():
    driver = init_browser()
    try:
        # 1. 登录与Cookies处理
        cookies_full_path = config.path.project_root / COOKIES_PATH
        if not os.path.exists(cookies_full_path):
            driver.get(BASE_URL)
            input("请手动登录后按回车保存Cookies...")
            save_cookies(driver)
        else:
            driver.get(BASE_URL)
            load_cookies(driver)
        
        # 2. 遍历所有CPU型号
        result = {
            "date": pd.Timestamp.now().strftime("%Y-%m-%d"),
            "time": pd.Timestamp.now().strftime("%H:%M:%S")
        }
        
        for cpu in CPUS:
            # 构造目标URL
            target_url = f"{BASE_URL}/search?q={cpu}"
            driver.get(target_url)
            print(f"当前页面标题（{cpu}）:", driver.title)
            
            # 3. 滚动加载数据
            all_prices = []
            for attempt in range(2):  # 最多重试2次
                scroll_to_bottom(driver)
                prices = get_prices(driver)
                if prices:
                    all_prices.extend(prices)
                    break
                elif attempt == 0:
                    print(f"[重试] {cpu} 首次获取失败，尝试重新加载...")
                    driver.refresh()
                    time.sleep(3)
            
            # 4. 数据处理（取最低价）
            if all_prices:
                try:
                    # 清洗价格（移除¥符号并转为数字）
                    clean_prices = [float(p.replace("¥", "").strip()) for p in all_prices]
                    result[cpu] = clean_prices
                except ValueError:
                    print(f"[错误] {cpu} 价格格式异常: {all_prices}")
                    result[cpu] = None
            else:
                result[cpu] = None
                print(f"[警告] {cpu} 未获取到价格")
        
        # 5. 保存结果（确保列顺序）
        os.makedirs(config.path.project_root / config.path.data_dir, exist_ok=True)
        today = date.today().strftime("%Y-%m-%d")
        filename = config.path.get_data_path(f"{today}_input.csv")
        df = pd.DataFrame([result]).reindex(columns=["date", "time"] + CPUS)
        df.to_csv(filename, mode='a', header=not os.path.exists(filename), index=False)
        print("数据保存完成，最新记录：")
        print(df)
            
    except Exception as e:
        print(f"[主流程异常] {str(e)}")
    finally:
        driver.quit()
        print("浏览器已关闭")

if __name__ == "__main__":
    main()