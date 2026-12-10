from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from werkzeug.exceptions import UnprocessableEntity


def validate_film(data):
    fields = {"title", "director", "seats", "show_date"}
    if not isinstance(data, dict) or set(data) - {"show_date"} != fields - {"show_date"}:
        raise UnprocessableEntity("Укажите title, director и seats. Дата показа необязательна")
    result = {}
    for key in ("title", "director"):
        value = data[key]
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= 160:
            raise UnprocessableEntity(f"{key}: требуется текст длиной от 1 до 160 символов")
        result[key] = value.strip()
    if type(data["seats"]) is not int or not 1 <= data["seats"] <= 100:
        raise UnprocessableEntity("Количество мест должно быть целым от 1 до 100")
    result["seats"] = data["seats"]
    result["show_date"] = validate_date(data.get("show_date"))
    return result


def screening_finished(show_date):
    today = datetime.now(ZoneInfo("Europe/Kaliningrad")).date()
    return show_date is not None and date.fromisoformat(show_date) < today


def earliest_date():
    threshold = datetime.now(ZoneInfo("Europe/Kaliningrad")) + timedelta(days=1)
    if threshold.time() == time.min:
        return threshold.date()
    return threshold.date() + timedelta(days=1)


def validate_date(value):
    if value is None or value == "":
        return None
    try:
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError()
    except (TypeError, ValueError):
        raise UnprocessableEntity("Укажите дату показа в формате ГГГГ-ММ-ДД")
    minimum = earliest_date()
    if value < minimum.isoformat():
        raise UnprocessableEntity(f"До начала дня показа должно оставаться 24 часа. Ближайшая дата: {minimum:%d.%m.%Y}")
    return value
