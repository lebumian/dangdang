import scrapy
from scrapy.exceptions import CloseSpider
from bs4 import BeautifulSoup
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium import webdriver
from selenium.webdriver.common.by import By
import time
from ..items import EcommerceScraperItem

class DangdangSpider(scrapy.Spider):
    name = "dangdang_spider"
    allowed_domains = ["dangdang.com"]
    start_urls = ["http://category.dangdang.com/cp01.54.00.00.00.00.html"]

    def __init__(self, max_pages=5, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_pages = int(max_pages)
        self.page_counter = 0
        self.item_counter = 0

        options = EdgeOptions()
        options.add_argument('--headless')
        options.add_argument('--disable-gpu')

        self.driver = webdriver.Edge(
            service=EdgeService(executable_path="D:\\program\\edgedriver_win64\\msedgedriver.exe"),
            options=options
)

    def parse(self, response):
        self.driver.get(response.url)

        while self.page_counter < self.max_pages:
            time.sleep(2)
            soup = BeautifulSoup(self.driver.page_source, "lxml")
            books = soup.select(".bigimg li")

            if not books:
                self.logger.warning("⚠️ 未找到图书数据，可能页面结构变更或加载失败。")
                break

            for book in books:
                item = EcommerceScraperItem()
                item['title'] = self.extract_text(book, ".name")
                item['price'] = self.extract_text(book, ".price_n", "¥")
                item['author'] = self.extract_text(book, ".search_book_author span a")
                item['link'] = self.extract_attr(book, ".name a", "href")
                item['image'] = self.extract_attr(book, ".pic img", "src")
                self.item_counter += 1
                self.logger.info(f"📦 第 {self.item_counter} 项：{item['title']}")
                yield item

            self.page_counter += 1
            self.logger.info(f"📄 已抓取第 {self.page_counter} 页（最多 {self.max_pages} 页）")

            # 尝试翻页
            try:
                next_button = self.driver.find_element(By.CSS_SELECTOR, "a.next")
                if "disabled" in next_button.get_attribute("class"):
                    self.logger.info("🔚 没有更多分页，提前结束。")
                    break
                self.driver.execute_script("arguments[0].click();", next_button)
            except Exception as e:
                self.logger.warning(f"❌ 未找到下一页按钮，原因：{e}")
                break

    def extract_text(self, dom, selector, remove=None):
        tag = dom.select_one(selector)
        if tag:
            text = tag.get_text(strip=True)
            return text.replace(remove, "") if remove else text
        return None

    def extract_attr(self, dom, selector, attr):
        tag = dom.select_one(selector)
        return tag[attr] if tag and tag.has_attr(attr) else None

    def closed(self, reason):
        self.logger.info("🧹 关闭爬虫，释放浏览器驱动资源。")
        self.driver.quit()
