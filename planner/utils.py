from __future__ import annotations

from datetime import date, datetime, time
import re


TERM_ORDER = ("Spring", "Fall")


def normalize_course_id(subject: str | None, number: str | int | None) -> str:
    subject_text = str(subject or "").strip().upper()
    number_text = str(number or "").strip()
    number_text = re.sub(r"\s+", "", number_text)
    return f"{subject_text} {number_text}".strip()


def normalize_term_label(term_value: str | None = None, start_date: date | None = None) -> str:
    if term_value:
        text = str(term_value).strip()
        if text and re.search(r"\d{4}", text):
            return text
        if text in TERM_ORDER and start_date is not None:
            return f"{text} {start_date.year}"
        return text
    if start_date is None:
        return "Unknown Term"
    season = "Spring" if start_date.month <= 5 else "Fall"
    return f"{season} {start_date.year}"


def parse_date(value: object) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def parse_time(value: object) -> time | None:
    if value is None:
        return None
    if isinstance(value, time):
        return value
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    text = text.split("/")[0].strip()
    for fmt in ("%I:%M %p", "%H:%M", "%I:%M%p"):
        try:
            return datetime.strptime(text, fmt).time()
        except ValueError:
            continue
    return None


def parse_days(value: object) -> tuple[str, ...]:
    if value is None:
        return ()
    text = str(value).strip().upper()
    if not text or text == "NAN":
        return ()
    cleaned = re.sub(r"[^MTWRFSU]", "", text)
    return tuple(ch for ch in cleaned if ch in "MTWRFSU")


def next_terms(starting_term: str, max_semesters: int) -> list[str]:
    season, year_text = starting_term.split()
    year = int(year_text)
    terms = []
    current_season = season
    current_year = year
    for _ in range(max_semesters):
        terms.append(f"{current_season} {current_year}")
        if current_season == "Spring":
            current_season = "Fall"
        else:
            current_season = "Spring"
            current_year += 1
    return terms


def time_to_minutes(value: time | None) -> int | None:
    if value is None:
        return None
    return value.hour * 60 + value.minute
