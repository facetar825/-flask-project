import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFError
from sqlalchemy import text

from .extensions import csrf, db, login_manager, migrate


def create_app(test_config=None):
    """Собирает приложение. Отдельная функция позволяет запускать тестовую копию."""
    load_dotenv()
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///plandela.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("Задайте SECRET_KEY в файле .env")
    Path(app.instance_path).mkdir(exist_ok=True)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Сначала войдите в аккаунт."

    from .auth import bp as auth_bp
    from .tasks import bp as tasks_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)

    @app.get("/health")
    def health():
        db.session.execute(text("SELECT 1"))
        return {"status": "ok"}

    messages = {
        400: "Запрос не удалось обработать. Обновите страницу и попробуйте снова.",
        403: "Эта задача принадлежит другому пользователю.",
        404: "Такой страницы или задачи нет.",
        405: "Это действие нельзя выполнить таким способом.",
        413: "Слишком большой запрос.",
        500: "Произошла ошибка сервера. Попробуйте позже.",
    }

    def error_page(error):
        code = getattr(error, "code", 500)
        if code == 500:
            db.session.rollback()
        return render_template("error.html", code=code, message=messages[code]), code

    for code in messages:
        app.register_error_handler(code, error_page)
    app.register_error_handler(CSRFError, error_page)
    return app
