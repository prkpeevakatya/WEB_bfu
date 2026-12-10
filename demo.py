"""Демонстрация API киноклуба. Запускается в контейнере api или локально."""
import argparse
import os
import json
import secrets
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    base = parser.parse_args().url.rstrip("/")
    token = None

    def call(method, path, expected, data=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        body = json.dumps(data).encode() if data is not None else None
        req = Request(base + path, data=body, method=method, headers=headers)
        try:
            response = urlopen(req, timeout=10)
        except HTTPError as error:
            response = error
        with response:
            result = json.loads(response.read() or b"null")
            print(method, path, response.status)
            if response.status != expected:
                raise RuntimeError(result)
            return result

    profile = {"username": "demo_" + secrets.token_hex(4), "password": secrets.token_urlsafe(16)}
    call("POST", "/register", 201, profile)
    token = call("POST", "/login", 200, profile)["token"]
    call("GET", "/me", 200)
    film = {"title": "Солярис", "director": "Андрей Тарковский", "seats": 1, "show_date": "2099-05-01"}
    if not os.getenv("CINEMA_ORGANIZER_TOKEN"):
        call("POST", "/films", 403, film)
        call("GET", "/suggestions", 200)
        call("POST", "/logout", 204)
        call("GET", "/me", 401)
        return
    viewer_token = token
    token = os.environ["CINEMA_ORGANIZER_TOKEN"]
    call("POST", "/films", 422, {**film, "seats": 0})
    number = call("POST", "/films", 201, film)["id"]
    path = f"/films/{number}"
    call("GET", path, 200)
    call("PUT", path, 200, film)
    token = viewer_token
    booking = call("POST", path + "/bookings", 201)
    call("POST", path + "/bookings", 409)
    call("GET", "/me/bookings", 200)
    call("DELETE", f"/me/bookings/{booking['id']}", 204)
    token = os.environ["CINEMA_ORGANIZER_TOKEN"]
    call("DELETE", path, 204)
    token = viewer_token
    call("GET", path, 404)
    call("POST", "/logout", 204)
    call("GET", "/me", 401)


if __name__ == "__main__":
    main()
