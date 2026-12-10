import sqlite3

from flask import Blueprint
from werkzeug.exceptions import Conflict, Forbidden, NotFound

from auth import current_user
from database import get_db
from validation import screening_finished

bookings = Blueprint("bookings", __name__)

MY_BOOKINGS = """
    SELECT b.id, f.id AS film_id, f.title, f.director, f.show_date, f.date_changed
    FROM bookings AS b JOIN films AS f ON f.id = b.film_id
    WHERE b.user_id = ? ORDER BY b.id DESC
"""


@bookings.post("/films/<int:number>/bookings")
def reserve(number):
    user = current_user()
    if user['is_organizer']:
        raise Forbidden('Бронирование доступно только зрителям')
    db = get_db()
    with db:
        db.execute("BEGIN IMMEDIATE")
        film = db.execute("SELECT seats, show_date FROM films WHERE id=?", (number,)).fetchone()
        if film is None:
            raise NotFound("Показ не найден")
        if screening_finished(film["show_date"]):
            raise Conflict("Показ завершён")
        count = db.execute("SELECT count(*) FROM bookings WHERE film_id=?", (number,)).fetchone()[0]
        if count >= film["seats"]:
            raise Conflict("Свободных мест нет")
        try:
            row = db.execute(
                "INSERT INTO bookings(film_id,user_id) VALUES (?,?) RETURNING id,film_id",
                (number, user["id"]),
            ).fetchone()
        except sqlite3.IntegrityError:
            raise Conflict("У вас уже есть место на этот показ")
    return dict(row), 201


@bookings.get("/me/bookings")
def my_bookings():
    user = current_user()
    return [dict(row) for row in get_db().execute(MY_BOOKINGS, (user["id"],))]


@bookings.delete("/me/bookings/<int:number>")
def cancel(number):
    user = current_user()
    db = get_db()
    with db:
        result = db.execute("DELETE FROM bookings WHERE id=? AND user_id=?", (number, user["id"]))
        if not result.rowcount:
            raise NotFound("Бронь не найдена")
    return "", 204
