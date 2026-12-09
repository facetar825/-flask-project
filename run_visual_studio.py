"""Локальный запуск из Visual Studio: F5 или Ctrl+F5."""
import webbrowser
from threading import Timer

from flask_migrate import upgrade

from app import create_app


def main():
    # Локальная база отделена от Docker, даже если в .env задан путь контейнера.
    app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite:///plandela.db"})
    with app.app_context():
        upgrade()
    Timer(1, lambda: webbrowser.open("http://localhost:5001")).start()
    # Перезагрузчик выключен, чтобы отладчик Visual Studio работал в одном процессе.
    app.run(host="127.0.0.1", port=5001, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
