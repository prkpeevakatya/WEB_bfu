from flask import Flask, request, send_from_directory

import os

from werkzeug.exceptions import Forbidden
from suggestions import ideas
from auth import auth, current_user
from bookings import bookings
from database import configure, get_db
from repository import FilmRepository
from service import FilmService

app = Flask(__name__)
configure(app)
app.register_blueprint(ideas)
app.register_blueprint(auth)
app.register_blueprint(bookings)


def service(write=False):
    owner_id = None
    if write:
        user = current_user()
        if not user["is_organizer"]:
            raise Forbidden("Управлять показами может только организатор")
        owner_id = user["id"]
    return FilmService(FilmRepository(get_db(), owner_id))


@app.get("/")
def index():
    return {"service": "Студенческий киноклуб"}


@app.get("/openapi.json")
def specification():
    return send_from_directory(app.root_path, "openapi.json")


@app.get("/films")
def catalog():
    return FilmRepository(get_db()).all()


@app.get("/films/<int:number>")
def detail(number):
    return service().get(number)


@app.post("/films")
def create():
    film = service(write=True).create(request.get_json())
    return film, 201, {"Location": f"/films/{film['id']}"}


@app.put("/films/<int:number>")
def update(number):
    return service(write=True).update(number, request.get_json())


@app.get("/schedule-limit")
def schedule_limit():
    from validation import earliest_date
    return {"minimum": earliest_date().isoformat()}, {"Cache-Control": "no-store"}


@app.put("/films/<int:number>/date")
def reschedule(number):
    return service(write=True).reschedule(number, request.get_json())


@app.delete("/films/<int:number>")
def remove(number):
    service(write=True).delete(number)
    return "", 204


from werkzeug.exceptions import HTTPException


@app.errorhandler(HTTPException)
def http_error(error):
    app.logger.warning("%s %s: %s", request.method, request.path, error.code)
    response = error.get_response()
    response.data = app.json.dumps({"error": error.description, "status": error.code})
    response.content_type = "application/json"
    return response


@app.errorhandler(Exception)
def server_error(error):
    app.logger.exception("Ошибка обработки запроса")
    return {"error": "Внутренняя ошибка сервера", "status": 500}, 500


@app.after_request
def cors(response):
    origin = request.headers.get("Origin")
    response.vary.add("Origin")
    if origin == os.getenv("CORS_ORIGIN", "https://localhost:18443"):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return response
