import tkinter as tk
from tkinter import messagebox
import threading
import subprocess
import os
import psutil

class ScrapyGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("DangScraper 控制面板")
        self.process = None
        self.paused = False

        # 输入区域
        tk.Label(root, text="最大页数：").grid(row=0, column=0)
        self.page_entry = tk.Entry(root)
        self.page_entry.insert(0, "5")
        self.page_entry.grid(row=0, column=1)

        tk.Label(root, text="输出文件（.jl）：").grid(row=1, column=0)
        self.output_entry = tk.Entry(root)
        self.output_entry.insert(0, "books.jl")
        self.output_entry.grid(row=1, column=1)

        # 控制按钮
        self.start_btn = tk.Button(root, text="开始爬取", command=self.start_crawl)
        self.start_btn.grid(row=2, column=0, pady=10)

        self.stop_btn = tk.Button(root, text="停止", command=self.stop_crawl, state=tk.DISABLED)
        self.stop_btn.grid(row=2, column=1)

        self.pause_btn = tk.Button(root, text="暂停", command=self.pause_resume, state=tk.DISABLED)
        self.pause_btn.grid(row=2, column=2)

        # 日志显示区域
        self.log_text = tk.Text(root, height=15, width=70)
        self.log_text.grid(row=3, column=0, columnspan=3, padx=10, pady=5)
        self.log("🕷️ 欢迎使用 DangScraper 控制面板")

    def log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)

    def start_crawl(self):
        pages = self.page_entry.get()
        output_file = self.output_entry.get().strip()

        if not output_file.endswith(".jl"):
            messagebox.showerror("错误", "输出文件必须以 .jl 结尾")
            return

        if not pages.isdigit():
            messagebox.showerror("错误", "最大页数必须是数字")
            return

        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.NORMAL)
        self.log(f"📦 准备爬取最大 {pages} 页，输出文件：{output_file}")

        def run_spider():
            cmd = f"scrapy crawl dangdang_spider -a max_pages={pages} -o {output_file}"
            self.process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")

            for line in self.process.stdout:
                self.log(line.strip())
            self.process.wait()
            self.log("✅ 爬虫已完成或退出")
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.DISABLED)
            self.pause_btn.config(text="暂停")
            self.paused = False

        threading.Thread(target=run_spider).start()

    def stop_crawl(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.log("❌ 已手动终止爬虫")
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.DISABLED)
            self.pause_btn.config(text="暂停")
            self.paused = False

    def pause_resume(self):
        if not self.process:
            return

        proc = psutil.Process(self.process.pid)
        try:
            if not self.paused:
                for child in proc.children(recursive=True):
                    child.suspend()
                proc.suspend()
                self.paused = True
                self.pause_btn.config(text="继续")
                self.log("⏸️ 已暂停爬虫")
            else:
                for child in proc.children(recursive=True):
                    child.resume()
                proc.resume()
                self.paused = False
                self.pause_btn.config(text="暂停")
                self.log("▶️ 已继续爬虫")
        except psutil.Error as e:
            self.log(f"⚠️ 暂停/继续出错：{e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = ScrapyGUI(root)
    root.mainloop()
