class FilmRepository:
    def __init__(self, db):
        self.db = db

    def all(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM films ORDER BY id")]

    def get(self, number):
        row = self.db.execute("SELECT * FROM films WHERE id = ?", (number,)).fetchone()
        return dict(row) if row else None

    def create(self, data):
        with self.db:
            row = self.db.execute(
                "INSERT INTO films(title, director, seats) VALUES (:title, :director, :seats) RETURNING *",
                data,
            ).fetchone()
        return dict(row)

    def update(self, number, data):
        with self.db:
            row = self.db.execute(
                "UPDATE films SET title=:title, director=:director, seats=:seats WHERE id=:id RETURNING *",
                {**data, "id": number},
            ).fetchone()
        return dict(row) if row else None

    def delete(self, number):
        with self.db:
            result = self.db.execute("DELETE FROM films WHERE id = ?", (number,))
        return result.rowcount == 1
