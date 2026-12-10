from werkzeug.exceptions import Conflict, Forbidden


class FilmRepository:
    def __init__(self, db, owner_id=None):
        self.owner_id = owner_id
        self.db = db

    def all(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM films ORDER BY id")]

    def get(self, number):
        row = self.db.execute("SELECT * FROM films WHERE id = ?", (number,)).fetchone()
        return dict(row) if row else None

    def create(self, data):
        with self.db:
            row = self.db.execute(
                "INSERT INTO films(title, director, seats, owner_id) VALUES (:title, :director, :seats, :owner_id) RETURNING *",
                {**data, "owner_id": self.owner_id},
            ).fetchone()
        return dict(row)

    def update(self, number, data):
        with self.db:
            self.check_capacity(number, data["seats"])
            row = self.db.execute(
                "UPDATE films SET title=:title, director=:director, seats=:seats WHERE id=:id RETURNING *",
                {**data, "id": number},
            ).fetchone()
        return dict(row) if row else None

    def delete(self, number):
        with self.db:
            self.check_capacity(number, 0)
            result = self.db.execute("DELETE FROM films WHERE id = ?", (number,))
        return result.rowcount == 1

    def check_capacity(self, number, capacity):
        self.db.execute("BEGIN IMMEDIATE")
        film = self.db.execute("SELECT owner_id FROM films WHERE id=?", (number,)).fetchone()
        if film is not None and film["owner_id"] != self.owner_id:
            raise Forbidden("Изменить показ может только его организатор")
        count = self.db.execute("SELECT count(*) FROM bookings WHERE film_id=?", (number,)).fetchone()[0]
        if count > capacity:
            raise Conflict("На показ уже забронированы места")
