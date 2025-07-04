import pymysql

def get_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="123456",
        database="dangdang_spider",
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor  # ✅ 必须有
    )
