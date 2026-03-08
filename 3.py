import pandas as pd
from datetime import date
import numpy as np 
from config import config

# 读取method文件并转换数值类型
method_path = config.path.project_root / config.path.method_csv
method_df = pd.read_csv(method_path, header=None, names=['model', 'standard_price'])
method_df['standard_price'] = pd.to_numeric(method_df['standard_price'], errors='coerce')
price_benchmark = method_df.dropna().set_index('model')['standard_price'].to_dict()
today = date.today().strftime("%Y-%m-%d")

# 读取output文件
output_path = config.path.get_data_path(f"{today}_output.csv")
output_df = pd.read_csv(output_path)

# 遍历每个型号列进行数据过滤和空值填充
for model in output_df.columns:
    if model in price_benchmark:
        benchmark = price_benchmark[model]
        # 转换为数值类型并过滤
        output_df[model] = pd.to_numeric(output_df[model], errors='coerce')
        valid_mask = (output_df[model] >= benchmark - 20) & (output_df[model] <= benchmark + 20)
        output_df[model] = output_df[model].where(valid_mask)
        
        # 空值填充逻辑：先用上方数据填充，再用下方数据补充
        output_df[model] = output_df[model].ffill().bfill()

# 处理全空列：将完全为空的列填充为NaN
empty_cols = output_df.columns[output_df.isnull().all()]
output_df[empty_cols] = np.nan  # 确保全空列保持空值状态

# 保存处理结果（空值显示为空白）
clean_output_path = config.path.get_data_path(f"{today}_clean_output.csv")
output_df.to_csv(clean_output_path, index=False, na_rep='')