from werkzeug.exceptions import NotFound

from validation import validate_film


class FilmService:
    def __init__(self, repository):
        self.repository = repository

    def get(self, number):
        film = self.repository.get(number)
        if film is None:
            raise NotFound("Фильм не найден")
        return film

    def create(self, data):
        return self.repository.create(validate_film(data))

    def update(self, number, data):
        film = self.repository.update(number, validate_film(data))
        if film is None:
            raise NotFound("Фильм не найден")
        return film

    def delete(self, number):
        if not self.repository.delete(number):
            raise NotFound("Фильм не найден")
