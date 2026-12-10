from werkzeug.exceptions import Conflict


from validation import screening_finished


class FilmRepository:
    def __init__(self, db, owner_id=None):
        self.owner_id = owner_id
        self.db = db

    def all(self):
        rows = self.db.execute("""
            SELECT f.*, f.seats - (SELECT count(*) FROM bookings b WHERE b.film_id=f.id) AS available
            FROM films f ORDER BY show_date IS NULL, show_date, id
        """)
        return [dict(row, finished=screening_finished(row["show_date"])) for row in rows]

    def get(self, number):
        row = self.db.execute("SELECT * FROM films WHERE id = ?", (number,)).fetchone()
        return dict(row) if row else None

    def create(self, data):
        with self.db:
            row = self.db.execute(
                "INSERT INTO films(title, director, seats, show_date, owner_id) VALUES (:title, :director, :seats, :show_date, :owner_id) RETURNING *",
                {**data, "owner_id": self.owner_id},
            ).fetchone()
        return dict(row)

    def update(self, number, data):
        with self.db:
            self.check_capacity(number, data["seats"])
            row = self.db.execute(
                "UPDATE films SET title=:title, director=:director, seats=:seats, show_date=:show_date WHERE id=:id RETURNING *",
                {**data, "id": number},
            ).fetchone()
            return self.get(number) if row else None

    def reschedule(self, number, value):
        with self.db:
            self.db.execute("UPDATE films SET show_date=? WHERE id=?", (value, number))
            return self.get(number)

    def delete(self, number):
        with self.db:
            self.check_capacity(number, 0)
            result = self.db.execute("DELETE FROM films WHERE id = ?", (number,))
        return result.rowcount == 1

    def check_capacity(self, number, capacity):
        self.db.execute("BEGIN IMMEDIATE")
        count = self.db.execute("SELECT count(*) FROM bookings WHERE film_id=?", (number,)).fetchone()[0]
        if count > capacity:
            raise Conflict("На показ уже забронированы места")
