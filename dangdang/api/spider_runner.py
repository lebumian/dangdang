import os
import sys
import subprocess
from dangdang.config_map.category_map import CATEGORY_MAP  # 用中文分类校验

def run_spider(category="小说", count=50):
    if category not in CATEGORY_MAP:
        raise ValueError(f"❌ 无效分类：{category}")

    base_dir = os.path.abspath(os.path.dirname(__file__))  # api/
    spider_path = os.path.abspath(os.path.join(base_dir, "..", "spider", "dangdang_selenium.py"))

    if not os.path.exists(spider_path):
        raise FileNotFoundError(f"❌ 找不到爬虫脚本：{spider_path}")

    args = [
        sys.executable,  # 当前 Python 解释器
        spider_path,
        "--category", category,
        "--count", str(count)
    ]

    print(f"🕷️ 启动命令：{' '.join(args)}")
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")

    if result.returncode != 0:
        print(f"❌ 错误：\n{result.stderr}")
        raise RuntimeError(f"爬虫运行失败：{result.stderr.strip()}")

    return result
