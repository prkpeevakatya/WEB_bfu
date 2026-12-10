from flask import Flask, request, send_from_directory

app = Flask(__name__)


@app.get("/")
def index():
    return {"service": "Студенческий киноклуб"}


@app.get("/openapi.json")
def specification():
    return send_from_directory(app.root_path, "openapi.json")


def read_film():
    data = request.get_json()
    return {key: data[key] for key in ('title', 'director', 'seats')}


from itertools import count

films = {}
numbers = count(1)


@app.get("/films")
def catalog():
    return list(films.values())


@app.get("/films/<int:number>")
def detail(number):
    if number not in films:
        return {"error": "Фильм не найден"}, 404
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
        return {"error": "Фильм не найден"}, 404
    films[number] = {"id": number, **read_film()}
    return films[number]


@app.delete("/films/<int:number>")
def remove(number):
    if films.pop(number, None) is None:
        return {"error": "Фильм не найден"}, 404
    return "", 204
