from flask import Blueprint, render_template, request, redirect, url_for, flash
from dangdang.api.db import get_connection
from dangdang.api.spider_runner import run_spider
from dangdang.config_map.category_map import CATEGORY_MAP
import traceback

books_blueprint = Blueprint("books", __name__)

@books_blueprint.route("/books")
def books_page():
    conn = get_connection()
    cursor = conn.cursor()

    q = request.args.get("q", "").strip()
    cat = request.args.get("category", "").strip()
    page = int(request.args.get("page", 1))
    size = 20
    offset = (page - 1) * size

    books = []
    try:
        conditions = []
        params = []

        if q:
            conditions.append("(title LIKE %s OR author LIKE %s)")
            params.extend([f"%{q}%", f"%{q}%"])
        if cat:
            conditions.append("category = %s")
            params.append(cat)

        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

        sql = f"""
            SELECT * FROM products
            {where_clause}
            ORDER BY id DESC
            LIMIT %s OFFSET %s
        """
        cursor.execute(sql, (*params, size, offset))
        books = cursor.fetchall()

    except Exception as e:
        flash(f"⚠️ 查询失败：{e}", "danger")
    finally:
        cursor.close()
        conn.close()

    prev_page = page - 1 if page > 1 else None
    next_page = page + 1 if len(books) == size else None

    return render_template(
        "books.html",
        books=books,
        q=q,
        category=cat,
        prev_page=prev_page,
        next_page=next_page,
        current_page=page,
        categories=CATEGORY_MAP.keys()
    )



from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from dangdang.api.db import get_connection  # ✅ 你的数据库连接函数

bp_center = Blueprint('center', __name__, url_prefix='/center')

@bp_center.route('/')
def center_home():
    return render_template('center/index.html')  # 控制台主页（模块导航）

@bp_center.route('/profile', methods=['GET', 'POST'])
def center_profile():
    user_id = session.get('user_id')
    if not user_id:
        flash("⚠️ 用户未登录", "warning")
        return redirect(url_for("users.login_page"))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        if request.method == 'POST':
            gender = request.form.get("gender") or None
            phone = request.form.get("phone") or None
            email = request.form.get("email") or None

            cursor.execute(
                "UPDATE users SET gender=%s, phone=%s, email=%s WHERE id=%s",
                (gender, phone, email, user_id)
            )
            conn.commit()
            flash("✅ 信息已更新", "success")
            return redirect(url_for("center.center_profile"))

        # GET 请求：查询当前用户信息
        cursor.execute("SELECT id, username, created_at, gender, phone, email FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()

        return render_template("center/profile.html", user=user)
    finally:
        cursor.close()
        conn.close()

@bp_center.route('/sellers')
def center_sellers():
    user_id = session.get('user_id')
    if not user_id:
        flash("⚠️ 用户未登录", "warning")
        return redirect(url_for("users.login_page"))

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sellers WHERE owner_id = %s", (user_id,))
    sellers = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("center/sellers.html", sellers=sellers)

@books_blueprint.route("/books/<int:book_id>")
def book_detail(book_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM products WHERE id = %s", (book_id,))
        book = cursor.fetchone()
        if not book:
            return "📚 图书未找到", 404
    except Exception as e:
        return f"⚠️ 查询失败：{e}", 500

    return render_template("book_detail.html", book=book, category=book.get("category"))


@books_blueprint.route("/books/visual")
def books_visual():
    category = request.args.get("category", "").strip()
    conn = get_connection()
    cursor = conn.cursor()

    price_list = []

    try:
        if category:
            cursor.execute("""
                SELECT price FROM products 
                WHERE price IS NOT NULL AND price > 0 AND category = %s
            """, (category,))
        else:
            cursor.execute("""
                SELECT price FROM products 
                WHERE price IS NOT NULL AND price > 0
            """)
        rows = cursor.fetchall()
        price_list = [
            float(row["price"]) for row in rows
            if row.get("price") not in (None, "") and float(row["price"]) > 0
        ]

        flash(f"✅ 当前加载价格数据：{len(price_list)} 条", "info")
    except Exception as e:
        flash(f"⚠️ 数据分析失败：{e}", "danger")

    return render_template(
        "books_visual.html",
        category=category,
        categories=CATEGORY_MAP.keys(),
        prices=price_list
    )

@books_blueprint.route("/run_spider", methods=["POST"])
def run_spider_from_web():
    category = request.form.get("category") or "小说"
    count = int(request.form.get("count") or "50")

    # 检查商户是否存在
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, company_name FROM sellers")
    seller_ids = cursor.fetchall()
    cursor.close()
    conn.close()

    if not seller_ids:
        flash("⚠️ 当前没有商户，请先创建商户", "warning")
        return redirect(url_for("center.create_seller"))

    try:
        run_spider(category=category, count=count)
        flash("✅ 爬虫采集完成，数据已写入统一表", "success")
    except Exception as e:
        flash(f"❌ 爬虫执行失败：{e}", "danger")
        traceback.print_exc()

    return redirect(url_for("books.books_page", category=category))

