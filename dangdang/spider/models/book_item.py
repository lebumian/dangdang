from datetime import datetime
from selenium.webdriver.common.by import By

class BookItem:
    def __init__(self, raw_element, category, seller_id):
        self.el = raw_element
        self.category = category
        self.seller_id = seller_id
        self.title = None
        self.link = None
        self.cover_url = None  # ✅ 统一字段名
        self.price = 0.0
        self.author = None
        self.publisher = None
        self.publish_date = None
        self.comments = None

        self.parse()

    def clean_date(self, value):
        if not value:
            return None
        value = value.strip().lstrip("/")
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except:
            return None

    def parse(self):
        try:
            # 书名和详情页链接
            self.title = self.el.find_element(By.CSS_SELECTOR, ".name").text.strip()
            self.link = self.el.find_element(By.CSS_SELECTOR, ".name a").get_attribute("href")

            # ✅ 封面图解析逻辑（优先 data-original，兜底 src，不滚动）
            try:
                img_el = self.el.find_element(By.CSS_SELECTOR, ".pic img")
                src = img_el.get_attribute("data-original")
                if not src:
                    src = img_el.get_attribute("src")

                if src:
                    src = src.strip()
                    if src.startswith("//"):
                        src = "https:" + src
                    elif src.startswith("/"):
                        src = "https://category.dangdang.com" + src
                    # 过滤掉占位图或非图片链接
                    if "url_none.png" in src or not (src.lower().endswith(".jpg") or src.lower().endswith(".png")):
                        src = None

                self.cover_url = src or "https://via.placeholder.com/180x240?text=No+Image"
                print(f"📷 封面图解析结果：{self.cover_url}")

            except Exception as e:
                print(f"⚠️ 封面图解析失败：{e}")
                self.cover_url = "https://via.placeholder.com/180x240?text=No+Image"

            # 价格
            raw_price = self.el.find_element(By.CSS_SELECTOR, ".search_now_price").text.strip()
            self.price = float(raw_price.replace("¥", "").replace("￥", "")) if raw_price else 0.0

            # 作者、出版社、出版日期
            author_block = self.el.find_element(By.CSS_SELECTOR, ".search_book_author")
            author_text = author_block.text.strip()
            self.author = author_text.split("/")[0].strip()

            try:
                self.publisher = author_block.find_elements(By.TAG_NAME, "a")[-1].text.strip()
            except:
                self.publisher = None

            try:
                spans = author_block.find_elements(By.TAG_NAME, "span")
                raw_date = next((s.text.strip() for s in spans if "/" in s.text and "-" in s.text), None)
                self.publish_date = self.clean_date(raw_date)
            except:
                self.publish_date = None

            # 评论数
            try:
                self.comments = self.el.find_element(By.CSS_SELECTOR, ".search_comment_num").text.strip()
            except:
                self.comments = None

        except Exception as e:
            print(f"❌ BookItem 解析失败：{e}")

    def as_dict(self):
        return {
            "title": self.title,
            "author": self.author,
            "publisher": self.publisher,
            "publish_date": self.publish_date,
            "price": self.price,
            "comments": self.comments,
            "cover_url": self.cover_url,  # ✅ 统一字段名
            "link": self.link,
            "category": self.category,
            "seller_id": self.seller_id
        }
