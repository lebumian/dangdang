from flask import Blueprint, request, render_template, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from dangdang.api.db import get_connection
import datetime

users_blueprint = Blueprint("users", __name__)

def render_auth(mode="login"):
    return render_template("auth.html", mode=mode)

def get_user_by_username(username):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

@users_blueprint.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        user = get_user_by_username(username)

        if not user or not check_password_hash(user["password"], password):
            flash("❌ 用户名或密码错误", "danger")
            return render_auth("login")

        session["user_id"] = user["id"]
        flash(f"✅ 欢迎回来，{username}", "success")
        return redirect(url_for("center.center_home"))

    return render_auth("login")

@users_blueprint.route("/register", methods=["GET", "POST"])
def register_page():
    if request.method == "POST":
        form = request.form
        username = form.get("username", "").strip()
        password = form.get("password", "").strip()
        gender = form.get("gender") or None

        if not username or not password:
            flash("❌ 用户名和密码是必填项", "danger")
            return render_auth("register")

        if get_user_by_username(username):
            flash("❌ 用户名已存在", "danger")
            return render_auth("register")

        hashed_pw = generate_password_hash(password)

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (username, password, gender, created_at)
            VALUES (%s, %s, %s, %s)
        """, (
            username, hashed_pw, gender, datetime.datetime.now()
        ))

        conn.commit()
        cursor.close()
        conn.close()

        flash("✅ 注册成功，请登录", "success")
        return redirect(url_for("users.login_page"))

    return render_auth("register")
