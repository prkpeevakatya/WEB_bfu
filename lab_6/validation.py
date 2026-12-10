from werkzeug.exceptions import UnprocessableEntity


def validate_film(data):
    fields = {"title", "director", "seats"}
    if not isinstance(data, dict) or set(data) != fields:
        raise UnprocessableEntity("Укажите title, director и seats")
    result = {}
    for key in ("title", "director"):
        value = data[key]
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= 160:
            raise UnprocessableEntity(f"{key}: требуется текст длиной от 1 до 160 символов")
        result[key] = value.strip()
    if type(data["seats"]) is not int or not 1 <= data["seats"] <= 100:
        raise UnprocessableEntity("Количество мест должно быть целым от 1 до 100")
    result["seats"] = data["seats"]
    return result
