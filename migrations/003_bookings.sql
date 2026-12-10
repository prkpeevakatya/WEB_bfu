CREATE TABLE bookings (
    id INTEGER PRIMARY KEY,
    film_id INTEGER NOT NULL REFERENCES films(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    UNIQUE(film_id,user_id)
);
CREATE INDEX idx_bookings_user ON bookings(user_id,id DESC);
