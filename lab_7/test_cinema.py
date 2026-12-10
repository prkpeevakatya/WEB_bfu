import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from werkzeug.exceptions import UnprocessableEntity

from app import app
from database import migrate
from service import FilmService

FILM = {"title": "Солярис", "director": "А. Тарковский", "seats": 2}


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
