import os
import secrets
from flask import Flask, redirect, url_for
from api.routes_api import api_blueprint
from api.routes_books import books_blueprint
from api.routes_users import users_blueprint
from api.routes_center import bp_center
from config_map.category_map import CATEGORY_MAP

# 创建唯一实例，并指定模板目录
app = Flask(__name__, template_folder="templates")
app.secret_key = secrets.token_hex(16)

# 注册蓝图
app.register_blueprint(users_blueprint)
app.register_blueprint(api_blueprint)
app.register_blueprint(books_blueprint)
app.register_blueprint(bp_center)

@app.route("/")
def index():
    return redirect(url_for("users.login_page"))

@app.context_processor
def inject_categories():
    return dict(all_categories=CATEGORY_MAP.keys())

if __name__ == "__main__":
    app.run(debug=True)
