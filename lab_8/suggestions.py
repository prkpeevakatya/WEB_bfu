from flask import Blueprint, request
from werkzeug.exceptions import Conflict, Forbidden, NotFound, UnprocessableEntity

from auth import current_user
from database import get_db

ideas = Blueprint("suggestions", __name__)


@ideas.get("/suggestions")
def suggestions():
    viewer = current_user()["id"] if request.headers.get("Authorization") else None
    rows = get_db().execute("""
        SELECT s.id, s.title, u.username AS author, s.author_id, count(v.voter_id) AS votes,
               count(CASE WHEN v.voter_id = ? THEN 1 END) AS voted
        FROM suggestions s JOIN users u ON u.id = s.author_id
        LEFT JOIN votes v ON v.suggestion_id = s.id
        GROUP BY s.id ORDER BY votes DESC, s.id
    """, (viewer,))
    return [dict(row) for row in rows]


@ideas.post("/suggestions")
def propose():
    viewer = current_user()
    body = request.get_json()
    title = body.get("title") if isinstance(body, dict) else None
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 160:
        raise UnprocessableEntity("Введите название фильма (до 160 символов)")
    db = get_db()
    with db:
        result = db.execute("INSERT INTO suggestions(title,author_id) VALUES (?,?)",
                            (title.strip(), viewer["id"]))
    return {"id": result.lastrowid}, 201


@ideas.post("/suggestions/<int:number>/vote")
def vote(number):
    viewer = current_user()
    db = get_db()
    with db:
        row = db.execute("SELECT author_id FROM suggestions WHERE id=?", (number,)).fetchone()
        if row is None:
            raise NotFound("Предложение не найдено")
        if row["author_id"] == viewer["id"]:
            raise Forbidden("Можно голосовать только за чужие предложения")
        result = db.execute("INSERT INTO votes VALUES (?,?) ON CONFLICT DO NOTHING",
                            (number, viewer["id"]))
        if not result.rowcount:
            raise Conflict("Вы уже проголосовали")
    return "", 204


@ideas.delete("/suggestions/<int:number>")
def remove_suggestion(number):
    if not current_user()["is_organizer"]:
        raise Forbidden("Удалить предложение может только организатор")
    db = get_db()
    with db:
        db.execute("DELETE FROM votes WHERE suggestion_id=?", (number,))
        removed = db.execute("DELETE FROM suggestions WHERE id=?", (number,))
        if not removed.rowcount:
            raise NotFound("Предложение не найдено")
    return "", 204
