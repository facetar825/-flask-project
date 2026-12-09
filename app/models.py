from datetime import date, datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

STATUSES = {"todo": "Запланировано", "doing": "В работе", "done": "Готово"}
PRIORITIES = {"low": "Низкий", "normal": "Обычный", "high": "Высокий"}


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    tasks = db.relationship("Task", back_populates="owner", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    status = db.Column(db.String(10), nullable=False, default="todo")
    priority = db.Column(db.String(10), nullable=False, default="normal")
    due_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    owner = db.relationship("User", back_populates="tasks")
    __table_args__ = (
        db.CheckConstraint("status IN ('todo', 'doing', 'done')", name="valid_status"),
        db.CheckConstraint("priority IN ('low', 'normal', 'high')", name="valid_priority"),
    )

    @property
    def is_overdue(self):
        return self.due_date is not None and self.due_date < date.today() and self.status != "done"


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (ValueError, TypeError):
        return None
