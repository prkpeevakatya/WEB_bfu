import hashlib
import re
import secrets
import sqlite3

from flask import Blueprint, request
from werkzeug.exceptions import Conflict, Unauthorized, UnprocessableEntity
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db

auth = Blueprint("auth", __name__)


def credentials():
    data = request.get_json()
    if not isinstance(data, dict):
        raise UnprocessableEntity("Ожидается объект JSON")
    name, password = data.get("username"), data.get("password")
    if not isinstance(name, str) or not re.fullmatch(r"[\w.-]{3,40}", name):
        raise UnprocessableEntity("Логин: от 3 до 40 букв, цифр или знаков _.-")
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        raise UnprocessableEntity("Пароль: от 8 до 128 символов")
    return name, password


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_user():
    method, _, token = request.headers.get("Authorization", "").partition(" ")
    if method.lower() == "bearer" and token:
        user = get_db().execute(
            "SELECT users.id, username FROM sessions JOIN users ON users.id = user_id "
            "WHERE token_hash = ? AND expires > unixepoch()", (digest(token),)
        ).fetchone()
        if user:
            return dict(user)
    raise Unauthorized("Требуется действующий токен")


@auth.post("/register")
def register():
    name, password = credentials()
    db = get_db()
    try:
        with db:
            row = db.execute(
                "INSERT INTO users(username,password_hash) VALUES (?,?) RETURNING id,username",
                (name, generate_password_hash(password)),
            ).fetchone()
    except sqlite3.IntegrityError:
        raise Conflict("Логин уже занят")
    return dict(row), 201


@auth.post("/login")
def login():
    name, password = credentials()
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE username=?", (name,)).fetchone()
    if not user or not check_password_hash(user["password_hash"], password):
        raise Unauthorized("Неверный логин или пароль")
    token = secrets.token_urlsafe(32)
    with db:
        db.execute("DELETE FROM sessions WHERE expires <= unixepoch()")
        db.execute("INSERT INTO sessions VALUES (?,?,unixepoch()+3600)", (digest(token), user["id"]))
    return {"token": token, "expires_in": 3600}


@auth.get("/me")
def profile():
    return current_user()


@auth.post("/logout")
def logout():
    current_user()
    db = get_db()
    with db:
        db.execute("DELETE FROM sessions WHERE token_hash=?", (digest(request.headers["Authorization"].split()[1]),))
    return "", 204
