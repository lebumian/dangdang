from flask import Blueprint, request, jsonify
from dangdang.api.db import get_connection
from dangdang.api.spider_runner import run_spider

api_blueprint = Blueprint("api", __name__, url_prefix="/api")

@api_blueprint.route("/books")
def get_books():
    keyword = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    page = int(request.args.get("page", 1))
    size = int(request.args.get("size", 20))
    offset = (page - 1) * size

    conn = get_connection()
    cursor = conn.cursor()

    try:
        conditions = []
        params = []

        if keyword:
            conditions.append("(title LIKE %s OR author LIKE %s)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        if category:
            conditions.append("category = %s")
            params.append(category)

        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

        # 查询书籍
        sql_data = f"""
            SELECT * FROM products
            {where_clause}
            ORDER BY id DESC
            LIMIT %s OFFSET %s
        """
        cursor.execute(sql_data, (*params, size, offset))
        books = cursor.fetchall()

        # 查询总数
        sql_count = f"SELECT COUNT(*) AS total FROM products {where_clause}"
        cursor.execute(sql_count, tuple(params))
        total = cursor.fetchone()["total"]

        return jsonify({
            "status": "success",
            "total": total,
            "page": page,
            "size": size,
            "data": books
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        cursor.close()
        conn.close()

@api_blueprint.route("/spider/run", methods=["POST"])
def trigger_spider():
    data = request.get_json()
    category = data.get("category") or "小说"
    count = int(data.get("count") or 50)

    try:
        result= run_spider(category=category, count=count)
        return jsonify({
            "status": "success",
            "stdout": result.stdout,
            "stderr": result.stderr
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
