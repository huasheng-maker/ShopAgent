import os
import pandas as pd
import shutil
import random

# --- 配置参数 ---
SOURCE_IMAGE_DIR = r'E:\fashion-dataset\images'          # 原始图片文件夹
SOURCE_STYLE_DIR = r'E:\fashion-dataset\styles'          # 原始描述文件夹 (JSON)
IMAGES_CSV = r'E:\fashion-dataset\images.csv'            # 原始 images.csv
STYLES_CSV = r'E:\fashion-dataset\styles.csv'            # 原始 styles.csv

OUTPUT_DIR = 'subset_1000'           # 存放筛选结果的根目录
TARGET_IMAGE_DIR = os.path.join(OUTPUT_DIR, 'images')
TARGET_STYLE_DIR = os.path.join(OUTPUT_DIR, 'styles')
SAMPLE_SIZE = 1000                   # 抽取的数量
def main():
    os.makedirs(TARGET_IMAGE_DIR, exist_ok=True)
    os.makedirs(TARGET_STYLE_DIR, exist_ok=True)

    print("正在加载 CSV 元数据...")
    # 使用 sep=None 和 engine='python' 可以自动检测分隔符（逗号或制表符）
    df_images = pd.read_csv(IMAGES_CSV, on_bad_lines='skip', sep=None, engine='python')
    df_styles = pd.read_csv(STYLES_CSV, on_bad_lines='skip', sep=None, engine='python')

    # 清洗列名：去除前后的空格，防止 ' file_name' 这种坑
    df_images.columns = df_images.columns.str.strip()
    df_styles.columns = df_styles.columns.str.strip()

    # --- 自动寻找 ID 列 ---
    # 如果找不到 file_name，尝试找 image_id 或第一列
    img_col = 'file_name' if 'file_name' in df_images.columns else df_images.columns[0]
    style_col = 'id' if 'id' in df_styles.columns else df_styles.columns[0]
    
    print(f"使用图片列: [{img_col}], 使用样式列: [{style_col}]")

    # 提取 ID
    df_images['id_temp'] = df_images[img_col].apply(lambda x: str(x).split('.')[0])
    df_styles['id_temp'] = df_styles[style_col].astype(str)

    # 获取实际存在的文件名（去重，提高效率）
    available_img_files = set(f.split('.')[0] for f in os.listdir(SOURCE_IMAGE_DIR) if f.lower().endswith('.jpg'))
    available_json_files = set(f.split('.')[0] for f in os.listdir(SOURCE_STYLE_DIR) if f.lower().endswith('.json'))
    
    # 取交集
    common_ids = list(set(df_images['id_temp']) & 
                      set(df_styles['id_temp']) & 
                      available_img_files & 
                      available_json_files)

    print(f"完全匹配的有效数据共有 {len(common_ids)} 条")

    if not common_ids:
        print("错误：没有找到任何匹配的数据，请检查 ID 格式是否一致！")
        return

    sample_ids = random.sample(common_ids, min(len(common_ids), SAMPLE_SIZE))

    # 转换成 set 加快检索速度
    sample_set = set(sample_ids)

    # 筛选 CSV
    new_df_images = df_images[df_images['id_temp'].isin(sample_set)].drop(columns=['id_temp'])
    new_df_styles = df_styles[df_styles['id_temp'].isin(sample_set)].drop(columns=['id_temp'])

    # 执行复制
    count = 0
    for item_id in sample_ids:
        img_name = f"{item_id}.jpg"
        json_name = f"{item_id}.json"
        
        try:
            shutil.copy2(os.path.join(SOURCE_IMAGE_DIR, img_name), os.path.join(TARGET_IMAGE_DIR, img_name))
            shutil.copy2(os.path.join(SOURCE_STYLE_DIR, json_name), os.path.join(TARGET_STYLE_DIR, json_name))
            count += 1
        except FileNotFoundError:
            continue

    new_df_images.to_csv(os.path.join(OUTPUT_DIR, 'images_subset.csv'), index=False)
    new_df_styles.to_csv(os.path.join(OUTPUT_DIR, 'styles_subset.csv'), index=False)

    print(f"\n筛选完成！已提取 {count} 组样本到 {OUTPUT_DIR}")

if __name__ == "__main__":
    main()