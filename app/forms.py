from flask_wtf import FlaskForm
from wtforms import DateField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, EqualTo, Length, Optional, Regexp

from .models import PRIORITIES, STATUSES


def strip_text(value):
    return value.strip() if value else value


class LoginForm(FlaskForm):
    username = StringField("Логин", filters=[strip_text], validators=[DataRequired(message="Введите логин."), Length(max=30)])
    password = PasswordField("Пароль", validators=[DataRequired(message="Введите пароль."), Length(max=128)])
    submit = SubmitField("Войти")


class RegisterForm(LoginForm):
    username = StringField("Логин", filters=[strip_text], validators=[
        DataRequired(message="Введите логин."),
        Length(min=3, max=30, message="Логин должен содержать от 3 до 30 символов."),
        Regexp(r"^[A-Za-z0-9_]+$", message="Используйте латинские буквы, цифры и знак _.")])
    password = PasswordField("Пароль", validators=[
        DataRequired(message="Введите пароль."),
        Length(min=8, max=128, message="Пароль должен содержать от 8 до 128 символов.")])
    confirm = PasswordField("Повторите пароль", validators=[EqualTo("password", message="Пароли не совпадают.")])
    submit = SubmitField("Создать аккаунт")


class TaskForm(FlaskForm):
    title = StringField("Название", filters=[strip_text], validators=[
        DataRequired(message="Введите название задачи."), Length(max=120, message="Не больше 120 символов.")])
    description = TextAreaField("Описание", filters=[strip_text], validators=[Length(max=2000, message="Не больше 2000 символов.")])
    status = SelectField("Статус", choices=list(STATUSES.items()), default="todo", validate_choice=False)
    priority = SelectField("Приоритет", choices=list(PRIORITIES.items()), default="normal", validate_choice=False)
    due_date = DateField("Срок выполнения", validators=[Optional()], format="%Y-%m-%d")
    submit = SubmitField("Сохранить задачу")

    def validate(self, extra_validators=None):
        valid = super().validate(extra_validators)
        for field, choices in [(self.status, STATUSES), (self.priority, PRIORITIES)]:
            if field.data not in choices:
                field.errors.append("Выберите значение из списка.")
                valid = False
        if self.due_date.errors:
            self.due_date.errors = ["Введите корректную дату."]
        return valid


class EmptyForm(FlaskForm):
    """Защищает действия без полей ввода: выход и удаление."""
