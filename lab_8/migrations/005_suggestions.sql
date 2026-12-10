CREATE TABLE organizer (
    slot INTEGER PRIMARY KEY CHECK(slot = 1),
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id)
);
INSERT INTO organizer SELECT 1, id FROM users WHERE username = 'prkpeeva';
CREATE TABLE suggestions (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    author_id INTEGER NOT NULL REFERENCES users(id)
);
CREATE TABLE votes (
    suggestion_id INTEGER NOT NULL REFERENCES suggestions(id),
    voter_id INTEGER NOT NULL REFERENCES users(id),
    PRIMARY KEY (suggestion_id, voter_id)
);
