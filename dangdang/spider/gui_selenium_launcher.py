import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import subprocess
import threading
import os
from dangdang.config_map.category_map import CATEGORY_MAP

class SeleniumGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("📚 DangScraper 图书爬虫面板（实时导入数据库）")

        # 分类选择
        tk.Label(root, text="图书分类：").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.category_var = tk.StringVar()
        combo = ttk.Combobox(root, values=list(CATEGORY_MAP.keys()), state="readonly", textvariable=self.category_var)
        combo.set("小说")
        combo.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        # 抓取本数
        tk.Label(root, text="目标图书数量：").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.count_entry = tk.Entry(root)
        self.count_entry.insert(0, "60")
        self.count_entry.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        # 启动按钮
        tk.Button(root, text="开始爬取", command=self.start_spider, width=20, bg="#4CAF50", fg="white").grid(
            row=2, column=0, columnspan=2, pady=10
        )

        # 日志显示
        self.log_box = scrolledtext.ScrolledText(root, height=20, width=90, font=("Consolas", 10))
        self.log_box.grid(row=3, column=0, columnspan=3, padx=10, pady=10)
        self.log_box.configure(state="disabled")
        self.log("🕷️ 界面启动完成，准备爬虫")

    def log(self, msg):
        self.log_box.configure(state="normal")
        self.log_box.insert(tk.END, msg + "\n")
        self.log_box.see(tk.END)
        self.log_box.configure(state="disabled")

    def start_spider(self):
        category = self.category_var.get()
        count = self.count_entry.get()

        if not count.isdigit() or int(count) <= 0:
            messagebox.showerror("⚠️ 输入错误", "图书数量必须为正整数")
            return

        self.log(f"▶️ 正在爬取分类：{category}，图书数量：{count}")

        def run():
            script_path = os.path.abspath("ecommerce_scraper/selenium/spider/dangdang_selenium.py")  # ✅ 修正后的路径
            cmd = f'python selenium/spider/dangdang_selenium.py --category "{category}" --count {count}'
            try:
                process = subprocess.Popen(
                    cmd,
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    encoding="utf-8",
                    errors="replace"
                )
                for line in process.stdout:
                    self.log(line.strip())
                self.log("✅ 爬虫完成，数据已写入数据库")
            except Exception as e:
                self.log(f"❌ 执行失败：{e}")

        threading.Thread(target=run, daemon=True).start()

if __name__ == "__main__":
    root = tk.Tk()
    app = SeleniumGUI(root)
    root.mainloop()
