from flask import Flask, request, send_from_directory

from auth import auth
from bookings import bookings
from database import configure, get_db
from repository import FilmRepository
from service import FilmService

app = Flask(__name__)
configure(app)
app.register_blueprint(auth)
app.register_blueprint(bookings)


def service():
    return FilmService(FilmRepository(get_db()))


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
    film = service().create(request.get_json())
    return film, 201, {"Location": f"/films/{film['id']}"}


@app.put("/films/<int:number>")
def update(number):
    return service().update(number, request.get_json())


@app.delete("/films/<int:number>")
def remove(number):
    service().delete(number)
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
