from app import app
from bookings import MY_BOOKINGS
from database import get_db

with app.app_context():
    db = get_db()
    for title, query in [
        ("Без индекса бронирований", MY_BOOKINGS.replace("bookings AS b", "bookings AS b NOT INDEXED")),
        ("С индексом", MY_BOOKINGS),
    ]:
        print(title)
        for row in db.execute("EXPLAIN QUERY PLAN " + query, (1,)):
            print(row["detail"])
