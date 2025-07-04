from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from dangdang.api.db import get_connection
from flask import abort
from werkzeug.security import check_password_hash, generate_password_hash


bp_center = Blueprint('center', __name__, url_prefix='/center')

def current_user_id():
    uid = session.get('user_id')
    if not uid:
        flash("⚠️ 用户未登录", "warning")
        abort(401)
    return uid
@bp_center.route('/')
def center_home():
    return render_template('center/index.html')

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
            # 基本资料更新
            gender = request.form.get("gender") or None
            phone = request.form.get("phone") or None
            email = request.form.get("email") or None

            cursor.execute(
                "UPDATE users SET gender=%s, phone=%s, email=%s WHERE id=%s",
                (gender, phone, email, user_id)
            )

            # 修改密码（可选）
            old_password = request.form.get("old_password") or ""
            new_password = request.form.get("new_password") or ""
            confirm_password = request.form.get("confirm_password") or ""

            if old_password or new_password or confirm_password:
                # 先取出当前密码哈希
                cursor.execute("SELECT password FROM users WHERE id=%s", (user_id,))
                row = cursor.fetchone()
                if not row:
                    flash("❌ 用户不存在", "danger")
                    return redirect(url_for("center.center_profile"))

                # 验证旧密码
                if not check_password_hash(row['password'], old_password):
                    flash("❌ 原密码错误", "danger")
                    return redirect(url_for("center.center_profile"))

                # 验证新密码
                if new_password != confirm_password:
                    flash("❌ 两次输入的新密码不一致", "danger")
                    return redirect(url_for("center.center_profile"))

                if len(new_password) < 6:
                    flash("❌ 新密码长度不能少于6位", "danger")
                    return redirect(url_for("center.center_profile"))

                # 更新新密码（加密存储）
                new_hashed_pw = generate_password_hash(new_password)
                cursor.execute(
                    "UPDATE users SET password=%s WHERE id=%s",
                    (new_hashed_pw, user_id)
                )
                flash("✅ 密码已修改", "success")

            conn.commit()
            flash("✅ 信息已更新", "success")
            return redirect(url_for("center.center_profile"))

        # GET 请求：查询当前用户信息
        cursor.execute(
            "SELECT id, username, created_at, gender, phone, email FROM users WHERE id = %s",
            (user_id,)
        )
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
    try:
        cursor.execute(
            "SELECT id, company_name, description, created_at "
            "FROM sellers WHERE owner_id = %s ORDER BY id DESC",
            (user_id,)
        )
        sellers = cursor.fetchall()
        return render_template("center/sellers.html", sellers=sellers)
    finally:
        cursor.close()
        conn.close()

@bp_center.route('/sellers/create', methods=['POST'])
def create_seller():
    user_id = session.get('user_id')
    if not user_id:
        flash("⚠️ 请先登录", "warning")
        return redirect(url_for("users.login_page"))

    company_name = (request.form.get("company_name") or "").strip()
    description = (request.form.get("description") or "").strip() or None

    if not company_name:
        flash("❌ 商户名称不能为空", "danger")
        return redirect(url_for("center.center_sellers"))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO sellers (company_name, description, owner_id) VALUES (%s, %s, %s)",
            (company_name, description, user_id)
        )
        conn.commit()
        flash("✅ 商户创建成功", "success")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("center.center_sellers"))


@bp_center.route('/sellers/<int:seller_id>/edit', methods=['POST'])
def edit_seller(seller_id):
    user_id = current_user_id()
    name = (request.form.get("company_name") or "").strip()
    description = (request.form.get("description") or "").strip() or None
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE sellers SET company_name=%s, description=%s "
            "WHERE id=%s AND owner_id=%s",
            (name, description, seller_id, user_id)
        )
        conn.commit()
        flash("✅ 商户信息已更新", "success")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for("center.center_sellers"))

@bp_center.route('/sellers/delete', methods=['POST'])
def delete_sellers():
    user_id = current_user_id()
    ids = request.form.getlist('seller_ids')
    force = request.form.get('force')
    if not ids:
        flash("请选择要删除的商户", "warning")
        return redirect(url_for("center.center_sellers"))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        placeholders = ",".join(["%s"] * len(ids))
        # 检查上架商品
        cursor.execute(f"""
            SELECT seller_id, COUNT(*) FROM products
            WHERE status=1 AND seller_id IN ({placeholders})
            GROUP BY seller_id
        """, ids)
        active = cursor.fetchall()

        if active and force != '1':
            flash("所选商户存在正在售卖的商品，请确认后再删除", "danger")
            return redirect(url_for("center.center_sellers"))

        if active:
            cursor.execute(f"""
                UPDATE products SET status=0
                WHERE seller_id IN ({placeholders})
            """, ids)

        cursor.execute(f"""
            DELETE FROM products WHERE seller_id IN ({placeholders})
        """, ids)

        cursor.execute(f"""
            DELETE FROM sellers WHERE owner_id=%s AND id IN ({placeholders})
        """, [user_id, *ids])

        conn.commit()
        flash("✅ 商户删除完成", "success")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for("center.center_sellers"))

@bp_center.route('/sellers/<int:seller_id>')
def seller_detail(seller_id):
    user_id = current_user_id()
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id, company_name, description, created_at "
            "FROM sellers WHERE id=%s AND owner_id=%s",
            (seller_id, user_id)
        )
        seller = cursor.fetchone()
        if not seller:
            abort(404)

        status = request.args.get('status', 'all')
        where = ["seller_id=%s"]
        args = [seller_id]
        if status == '1':
            where.append("status=1")
        elif status == '0':
            where.append("status=0")
        where_sql = " AND ".join(where)

        cursor.execute(f"""
            SELECT id, title, price, comments, cover_url, link, status
            FROM products
            WHERE {where_sql}
            ORDER BY id DESC
        """, args)
        products = cursor.fetchall()

        return render_template("center/seller_detail.html", seller=seller, products=products, status=status)
    finally:
        cursor.close()
        conn.close()

@bp_center.route('/products/<int:pid>/up', methods=['POST'])
def product_up(pid):
    user_id = current_user_id()
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE products p
            JOIN sellers s ON s.id=p.seller_id
            SET p.status=1
            WHERE p.id=%s AND s.owner_id=%s
        """, (pid, user_id))
        conn.commit()
        flash("✅ 商品已上架", "success")
    finally:
        cursor.close()
        conn.close()
    return redirect(request.referrer or url_for("center.center_sellers"))

@bp_center.route('/products/<int:pid>/down', methods=['POST'])
def product_down(pid):
    user_id = current_user_id()
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE products p
            JOIN sellers s ON s.id=p.seller_id
            SET p.status=0
            WHERE p.id=%s AND s.owner_id=%s
        """, (pid, user_id))
        conn.commit()
        flash("✅ 商品已下架", "success")
    finally:
        cursor.close()
        conn.close()
    return redirect(request.referrer or url_for("center.center_sellers"))

@bp_center.route('/products/<int:pid>/delete', methods=['POST'])
def product_delete(pid):
    user_id = current_user_id()
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            DELETE p FROM products p
            JOIN sellers s ON s.id=p.seller_id
            WHERE p.id=%s AND s.owner_id=%s
        """, (pid, user_id))
        conn.commit()
        flash("✅ 商品已删除", "success")
    finally:
        cursor.close()
        conn.close()
    return redirect(request.referrer or url_for("center.center_sellers"))

@bp_center.route('/products/<int:pid>/edit', methods=['POST'])
def product_edit(pid):
    user_id = current_user_id()
    title = (request.form.get("title") or "").strip()
    price = request.form.get("price")
    cover_url = (request.form.get("cover_url") or "").strip()
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE products p
            JOIN sellers s ON s.id=p.seller_id
            SET p.title=%s, p.price=%s, p.cover_url=%s
            WHERE p.id=%s AND s.owner_id=%s
        """, (title, price, cover_url, pid, user_id))
        conn.commit()
        flash("✅ 商品信息已更新", "success")
    finally:
        cursor.close()
        conn.close()
    return redirect(request.referrer or url_for("center.center_sellers"))

@bp_center.route('/products/create', methods=['POST'])
def product_create():
    user_id = session.get('user_id')
    if not user_id:
        flash("⚠️ 请先登录", "warning")
        return redirect(url_for("users.login_page"))

    seller_id = request.form.get("seller_id")
    title = (request.form.get("title") or "").strip()
    price = request.form.get("price")
    cover_url = (request.form.get("cover_url") or "").strip()
    link = (request.form.get("link") or "").strip()
    comments = request.form.get("comments") or 0

    if not seller_id or not title or not price:
        flash("❌ 商品名称和价格不能为空", "danger")
        return redirect(url_for("center.seller_detail", seller_id=seller_id))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        # 确认商户归属当前用户
        cursor.execute("SELECT id FROM sellers WHERE id=%s AND owner_id=%s", (seller_id, user_id))
        if not cursor.fetchone():
            flash("❌ 无权限为该商户添加商品", "danger")
            return redirect(url_for("center.center_sellers"))

        cursor.execute("""
            INSERT INTO products (seller_id, title, price, cover_url, link, comments, status)
            VALUES (%s, %s, %s, %s, %s, %s, 0)
        """, (seller_id, title, price, cover_url, link, comments))
        conn.commit()
        flash("✅ 商品已添加（默认下架）", "success")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("center.seller_detail", seller_id=seller_id))
