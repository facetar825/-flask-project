from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from .extensions import db
from .forms import EmptyForm, TaskForm
from .models import PRIORITIES, STATUSES, Task

bp = Blueprint("tasks", __name__)


def get_owned_task(task_id):
    task = db.get_or_404(Task, task_id)
    if task.user_id != current_user.id:
        abort(403)
    return task


@bp.app_context_processor
def template_helpers():
    return {"statuses": STATUSES, "priorities": PRIORITIES, "action_form": EmptyForm()}


@bp.get("/")
@login_required
def index():
    status = request.args.get("status", "")
    query = request.args.get("q", "").strip()[:120]
    overdue = request.args.get("overdue") == "1"
    if status and status not in STATUSES:
        abort(400)
    statement = db.select(Task).where(Task.user_id == current_user.id)
    all_tasks = db.session.scalars(statement).all()
    if status:
        statement = statement.where(Task.status == status)
    if query:
        statement = statement.where(Task.title.contains(query, autoescape=True))
    if overdue:
        statement = statement.where(Task.due_date < date.today(), Task.status != "done")
    tasks = db.session.scalars(statement.order_by(Task.created_at.desc(), Task.id.desc())).all()
    stats = {"total": len(all_tasks), "done": sum(t.status == "done" for t in all_tasks),
             "overdue": sum(t.is_overdue for t in all_tasks)}
    return render_template("tasks.html", tasks=tasks, stats=stats, status=status, query=query, overdue=overdue)


@bp.route("/tasks/new", methods=["GET", "POST"])
@login_required
def create():
    form = TaskForm()
    if form.validate_on_submit():
        task = Task(user_id=current_user.id)
        form.populate_obj(task)
        db.session.add(task)
        db.session.commit()
        flash("Задача создана.", "success")
        return redirect(url_for("tasks.index"))
    return render_template("task_form.html", form=form, title="Новая задача")


@bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit(task_id):
    task = get_owned_task(task_id)
    form = TaskForm(obj=task)
    if form.validate_on_submit():
        form.populate_obj(task)
        db.session.commit()
        flash("Изменения сохранены.", "success")
        return redirect(url_for("tasks.index"))
    return render_template("task_form.html", form=form, title="Редактирование задачи")


@bp.route("/tasks/<int:task_id>/delete", methods=["GET", "POST"])
@login_required
def delete(task_id):
    task = get_owned_task(task_id)
    form = EmptyForm()
    if form.validate_on_submit():
        db.session.delete(task)
        db.session.commit()
        flash("Задача удалена.", "success")
        return redirect(url_for("tasks.index"))
    return render_template("delete.html", task=task, form=form)
