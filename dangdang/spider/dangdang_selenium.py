import time
import random
import argparse
from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from dangdang.spider.models.book_item import BookItem
from dangdang.api.db import get_connection
from dangdang.config_map.category_map import CATEGORY_MAP

def init_driver():
    driver_path = r"D:\program\edgedriver_win64\msedgedriver.exe"  # 本地驱动路径
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0"
    )
    return webdriver.Edge(service=Service(driver_path), options=options)

def get_seller_ids(cursor):
    cursor.execute("SELECT id FROM sellers")
    return [row["id"] for row in cursor.fetchall()]

def run_spider(category="小说", count=60):
    conn = get_connection()
    cursor = conn.cursor()
    driver = init_driver()

    try:
        seller_ids = get_seller_ids(cursor)
        if not seller_ids:
            print("⚠️ 没有商户可用，请先在个人中心创建商户")
            return

        url = CATEGORY_MAP.get(category) or list(CATEGORY_MAP.values())[0]
        driver.get(url)
        collected = 0
        page = 0

        while collected < count:
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".bigimg li"))
                )
            except:
                print("⚠️ 页面加载失败，跳过当前页")
                break

            items = driver.find_elements(By.CSS_SELECTOR, ".bigimg li")
            print(f"\n📄 第 {page + 1} 页，候选 {len(items)} 本，还需 {count - collected} 本")

            for el in items:
                if collected >= count:
                    break
                try:
                    seller_id = random.choice(seller_ids)
                    book = BookItem(el, category, seller_id)
                    data = book.as_dict()

                    print(f"📷 最终封面图：{data['cover_url']}")  # 调试输出

                    cursor.execute("""
                        INSERT INTO products 
                        (title, author, publisher, publish_date, price, comments, cover_url, link, category, seller_id)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        data["title"], data["author"], data["publisher"], data["publish_date"],
                        data["price"], data["comments"], data["cover_url"], data["link"],
                        data["category"], data["seller_id"]
                    ))

                    conn.commit()
                    collected += 1
                    print(f"✅ {data['title'][:28]:<30} ￥{data['price']:<6} {data['publisher'] or '-'} | {data['publish_date'] or '无效日期'}")

                except Exception as e:
                    print(f"🚫 跳过一项：{e}")

            if collected >= count:
                break

            try:
                next_btns = driver.find_elements(By.CSS_SELECTOR, "li.next a")
                if not next_btns:
                    print("🔚 未找到下一页链接")
                    break
                next_href = next_btns[0].get_attribute("href")
                if not next_href:
                    print("🔚 下一页链接为空")
                    break
                if not next_href.startswith("http"):
                    next_href = "https:" + next_href
                driver.get(next_href)
                time.sleep(random.uniform(1.0, 2.0))
                page += 1
            except Exception as e:
                print(f"⚠️ 翻页失败：{e}")
                break

        print(f"\n🎉 已采集并插入 {collected} 条记录到数据库 ✅")

    finally:
        driver.quit()
        cursor.close()
        conn.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--category", default="小说")
    parser.add_argument("--count", type=int, default=60)
    args = parser.parse_args()

    run_spider(category=args.category, count=args.count)
