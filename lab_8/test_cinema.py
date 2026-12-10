import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from werkzeug.exceptions import UnprocessableEntity

from app import app
from database import migrate, get_db
from service import FilmService

FILM = {"title": "Солярис", "director": "А. Тарковский", "seats": 2, "show_date": "2099-05-01"}


class RulesTest(unittest.TestCase):
    def test_bad_seats_never_reach_database(self):
        repo = Mock()
        for seats in (0, 101, True, 1.5, "2"):
            with self.subTest(seats=seats), self.assertRaises(UnprocessableEntity):
                FilmService(repo).create({**FILM, "seats": seats})
        repo.create.assert_not_called()

    def test_boundaries_and_trim(self):
        for seats in (1, 100):
            repo = Mock()
            FilmService(repo).create({**FILM, "title": " Солярис ", "seats": seats})
            repo.create.assert_called_once_with({**FILM, "seats": seats})


class ApiTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        old = app.config["DATABASE"]
        self.addCleanup(app.config.update, DATABASE=old)
        app.config["DATABASE"] = str(Path(directory.name) / "test.sqlite")
        with app.app_context():
            migrate()
        self.client = app.test_client()
        self.owner = self.account("organizer")
        with app.app_context(), get_db() as db:
            db.execute("INSERT INTO organizer SELECT 1,id FROM users WHERE username='organizer'")
        self.client.environ_base["HTTP_AUTHORIZATION"] = self.owner["Authorization"]

    def account(self, name):
        data = {"username": name, "password": "test-password"}
        self.assertEqual(self.client.post("/register", json=data).status_code, 201)
        token = self.client.post("/login", json=data).json["token"]
        return {"Authorization": "Bearer " + token}

    def test_crud(self):
        result = self.client.post("/films", json=FILM)
        self.assertEqual(result.status_code, 201)
        url = result.headers["Location"]
        self.assertEqual(self.client.get(url).json["title"], FILM["title"])
        self.assertEqual(len(self.client.get("/films").json), 1)
        self.assertEqual(self.client.put(url, json={**FILM, "seats": 3}).json["seats"], 3)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_invalid_film(self):
        result = self.client.post("/films", json={**FILM, "title": " "})
        self.assertEqual(result.status_code, 422)
        self.assertEqual(result.json["status"], 422)
        self.assertEqual(self.client.get("/films").json, [])

    def test_owner_and_session(self):
        url = self.client.post("/films", json=FILM).headers["Location"]
        stranger = self.account("visitor")
        self.assertEqual(self.client.put(url, json=FILM, headers=stranger).status_code, 403)
        self.assertEqual(self.client.delete(url, headers=stranger).status_code, 403)
        self.assertEqual(self.client.get("/me", headers=stranger).json["username"], "visitor")
        self.assertEqual(self.client.post("/logout", headers=stranger).status_code, 204)
        self.assertEqual(self.client.get("/me", headers=stranger).status_code, 401)

    def test_last_seat(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        url = self.client.post("/films", json={**FILM, "seats": 1}).headers["Location"]
        viewers = [self.account("first"), self.account("second")]
        barrier = Barrier(2)

        def reserve(headers):
            with app.test_client() as client:
                barrier.wait(timeout=5)
                return client.post(url + "/bookings", headers=headers).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            codes = list(pool.map(reserve, viewers))
        self.assertEqual(sorted(codes), [201, 409])
        winner, other = viewers[codes.index(201)], viewers[codes.index(409)]
        booking = self.client.get("/me/bookings", headers=winner).json[0]
        self.assertEqual(booking["title"], FILM["title"])
        path = f"/me/bookings/{booking['id']}"
        self.assertEqual(self.client.delete(path, headers=other).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 409)
        self.assertEqual(self.client.delete(path, headers=winner).status_code, 204)
        self.assertEqual(self.client.post(url + "/bookings", headers=other).status_code, 201)

    def test_suggestions_and_permissions(self):
        proposer = self.account("proposer")
        voter = self.account("voter")
        self.assertEqual(self.client.post("/films", headers=proposer, json=FILM).status_code, 403)
        response = self.client.post("/suggestions", headers=proposer, json={"title": "Солярис"})
        self.assertEqual(response.status_code, 201)
        url = f"/suggestions/{response.json['id']}/vote"
        self.assertEqual(self.client.post(url, headers=proposer).status_code, 403)
        self.assertEqual(self.client.post(url, headers=voter).status_code, 204)
        self.assertEqual(self.client.post(url, headers=voter).status_code, 409)
        row = self.client.get("/suggestions", headers=voter).json[0]
        self.assertEqual((row["votes"], row["voted"]), (1, 1))

    def test_booking_dates(self):
        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo

        today = datetime.now(ZoneInfo("Europe/Kaliningrad")).date()
        viewer = self.account("date_viewer")
        for day in (today - timedelta(days=1), today, today + timedelta(days=1), None):
            with self.subTest(day=day):
                number = self.client.post("/films", json=FILM).json["id"]
                with app.app_context(), get_db() as db:
                    db.execute("UPDATE films SET show_date=? WHERE id=?",
                               (day.isoformat() if day else None, number))
                ended = day is not None and day < today
                card = next(f for f in self.client.get("/films").json if f["id"] == number)
                self.assertEqual(card["finished"], ended)
                reply = self.client.post(f"/films/{number}/bookings", headers=viewer)
                self.assertEqual(reply.status_code, 409 if ended else 201)

    def test_cors(self):
        for origin, expected in [("https://localhost:18443", True), ("https://example.org", False)]:
            reply = self.client.options("/films", headers={"Origin": origin})
            self.assertEqual(reply.headers.get("Access-Control-Allow-Origin") == origin, expected)
