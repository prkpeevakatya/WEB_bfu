from flask import Flask, request, send_from_directory

app = Flask(__name__)


@app.get("/")
def index():
    return {"service": "Студенческий киноклуб"}


@app.get("/openapi.json")
def specification():
    return send_from_directory(app.root_path, "openapi.json")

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

from flask import abort
from validation import validate_film


def read_film():
    return validate_film(request.get_json())


from itertools import count

films = {}
numbers = count(1)


@app.get("/films")
def catalog():
    return list(films.values())


@app.get("/films/<int:number>")
def detail(number):
    if number not in films:
        abort(404, "Фильм не найден")
    return films[number]


@app.post("/films")
def create():
    data = read_film()
    number = next(numbers)
    films[number] = {"id": number, **data}
    return films[number], 201, {"Location": f"/films/{number}"}


@app.put("/films/<int:number>")
def update(number):
    if number not in films:
        abort(404, "Фильм не найден")
    films[number] = {"id": number, **read_film()}
    return films[number]


@app.delete("/films/<int:number>")
def remove(number):
    if films.pop(number, None) is None:
        abort(404, "Фильм не найден")
    return "", 204
