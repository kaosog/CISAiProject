from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

import pandas as pd

from planner.config import (
    CATALOG_CSCI_CORE_REQUIREMENTS,
    CATALOG_CSCI_CORE_TITLES,
    CATALOG_CSCI_ELECTIVE_OPTIONS,
    DEFAULT_PREREQUISITES,
    DEFAULT_REQUIREMENT_PRIORITY,
    PlanningConfig,
)
from planner.models import Course, MeetingTime, Offering, PlanningContext, Requirement, WorkbookSummary
from planner.utils import normalize_course_id, normalize_term_label, parse_date, parse_days, parse_time


ENROLLMENT_COLUMNS = {
    1: "subject",
    2: "number",
    3: "section",
    4: "title",
    6: "time_begin",
    7: "time_end",
    8: "days",
    9: "date_begin",
    10: "date_end",
    11: "credit",
    14: "enrolled",
}


def load_planning_context(config: PlanningConfig) -> PlanningContext:
    workbook_path = config.workbook_path
    with pd.ExcelFile(workbook_path) as excel:
        required_df = pd.read_excel(excel, sheet_name=config.required_sheet_name)
        enrollment_raw = pd.read_excel(excel, sheet_name=config.enrollment_sheet_name, header=None)
        workbook_summary = WorkbookSummary(
            sheets=tuple(excel.sheet_names),
            inferred_headers={
                config.required_sheet_name: [str(col) for col in required_df.columns.tolist()],
                config.enrollment_sheet_name: [
                    "subject",
                    "number",
                    "section",
                    "title",
                    "time_begin",
                    "time_end",
                    "days",
                    "date_begin",
                    "date_end",
                    "credit",
                    "enrolled",
                ],
            },
            sheet_shapes={
                config.required_sheet_name: (int(required_df.shape[0]), int(required_df.shape[1])),
                config.enrollment_sheet_name: (int(enrollment_raw.shape[0]), int(enrollment_raw.shape[1])),
            },
            notes=(
                "Enrollment Report uses a multi-row visual header; normalized section data begins at row 10 in the workbook.",
                "Required CS Split includes placeholder fall offerings for some required courses that were absent in the original report.",
                "Prerequisites are not present in the workbook and are supplied in planner.config.DEFAULT_PREREQUISITES.",
            ),
        )

    enrollment_offerings = _load_enrollment_offerings(enrollment_raw)
    requirements = _load_requirements(required_df, enrollment_offerings)
    offering_index = {(off.course_id, off.section, off.term): off for off in enrollment_offerings}
    offered_course_terms = {(off.course_id, off.term) for off in enrollment_offerings}

    required_offerings = _load_required_sheet_offerings(required_df)
    for offering in required_offerings:
        key = (offering.course_id, offering.section, offering.term)
        if (offering.course_id, offering.term) not in offered_course_terms and key not in offering_index:
            offering_index[key] = offering

    offerings_by_course: dict[str, list[Offering]] = defaultdict(list)
    for offering in offering_index.values():
        if offering.course_id in requirements:
            offerings_by_course[offering.course_id].append(offering)
    offerings_by_course = _prefer_primary_sections(offerings_by_course)

    courses = _build_courses(requirements, offerings_by_course)
    return PlanningContext(
        courses=courses,
        offerings_by_course={course_id: sorted(offs, key=lambda item: (item.term, item.section)) for course_id, offs in offerings_by_course.items()},
        requirements=requirements,
        workbook_summary=workbook_summary,
    )


def _load_requirements(required_df: pd.DataFrame, enrollment_offerings: list[Offering]) -> dict[str, Requirement]:
    clean_df = required_df.copy()
    clean_df = clean_df[clean_df["Subject"].notna()]
    clean_df = clean_df[clean_df["Subject"].astype(str).str.upper() != "NOTE"]
    requirements: dict[str, Requirement] = {}
    for _, row in clean_df.iterrows():
        course_id = normalize_course_id(row["Subject"], row["Nbr"])
        requirements[course_id] = Requirement(
            requirement_id=course_id,
            course_id=course_id,
            title=CATALOG_CSCI_CORE_TITLES.get(course_id, str(row["Title"]).strip()),
            credits=int(row["Credits"]),
            priority=DEFAULT_REQUIREMENT_PRIORITY.get(course_id, 0),
        )
    for course_id in CATALOG_CSCI_CORE_REQUIREMENTS:
        if course_id not in requirements:
            requirements[course_id] = Requirement(
                requirement_id=course_id,
                course_id=course_id,
                title=CATALOG_CSCI_CORE_TITLES.get(course_id, course_id),
                credits=_catalog_credit_default(course_id),
                priority=DEFAULT_REQUIREMENT_PRIORITY.get(course_id, 0),
            )
    existing_csci_courses = sorted({offering.course_id for offering in enrollment_offerings if offering.course_id.startswith("CSCI ")})
    for course_id in existing_csci_courses:
        if course_id in requirements:
            continue
        title = next((offering.title for offering in enrollment_offerings if offering.course_id == course_id and offering.title), course_id)
        credits = next((offering.credits for offering in enrollment_offerings if offering.course_id == course_id and offering.credits), _catalog_credit_default(course_id))
        priority = 2 if course_id in CATALOG_CSCI_ELECTIVE_OPTIONS else 1
        requirements[course_id] = Requirement(
            requirement_id=f"ELECTIVE:{course_id}",
            course_id=course_id,
            title=title,
            credits=credits,
            priority=priority,
        )
    return requirements


def _catalog_credit_default(course_id: str) -> int:
    return 1 if course_id == "CSCI 495" else 3


def _load_enrollment_offerings(enrollment_raw: pd.DataFrame) -> list[Offering]:
    data = enrollment_raw.iloc[9:, list(ENROLLMENT_COLUMNS.keys())].copy()
    data.columns = list(ENROLLMENT_COLUMNS.values())
    data = data[data["subject"].notna()]
    records = []
    for _, row in data.iterrows():
        subject = str(row["subject"]).strip().upper()
        number = str(row["number"]).strip()
        section = str(row["section"]).strip()
        course_id = normalize_course_id(subject, number)
        start_date = parse_date(row["date_begin"])
        end_date = parse_date(row["date_end"])
        meeting = MeetingTime(
            days=parse_days(row["days"]),
            start_time=parse_time(row["time_begin"]),
            end_time=parse_time(row["time_end"]),
        )
        records.append(
            {
                "course_id": course_id,
                "subject": subject,
                "number": number,
                "section": section,
                "title": str(row["title"]).strip(),
                "credits": int(row["credit"]),
                "term": normalize_term_label(start_date=start_date),
                "meeting": meeting,
                "start_date": start_date,
                "end_date": end_date,
            }
        )
    grouped: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for record in records:
        grouped[(record["course_id"], record["section"], record["term"])].append(record)

    offerings: list[Offering] = []
    for (course_id, section, term), group in grouped.items():
        first = group[0]
        meetings = tuple(item["meeting"] for item in group if not item["meeting"].is_async)
        if not meetings:
            meetings = tuple(item["meeting"] for item in group[:1])
        offerings.append(
            Offering(
                offering_id=f"{course_id}:{section}:{term}",
                course_id=course_id,
                section=section,
                term=term,
                title=first["title"],
                credits=first["credits"],
                meetings=meetings,
                source="Enrollment Report",
                start_date=first["start_date"],
                end_date=first["end_date"],
            )
        )
    return offerings


def _load_required_sheet_offerings(required_df: pd.DataFrame) -> list[Offering]:
    clean_df = required_df.copy()
    clean_df = clean_df[clean_df["Subject"].notna()]
    clean_df = clean_df[clean_df["Subject"].astype(str).str.upper() != "NOTE"]
    offerings: list[Offering] = []
    for _, row in clean_df.iterrows():
        course_id = normalize_course_id(row["Subject"], row["Nbr"])
        term = normalize_term_label(str(row["Assigned Term"]).strip(), parse_date("2026-01-01"))
        if term == "Fall":
            term = "Fall 2026"
        elif term == "Spring":
            term = "Spring 2026"
        meeting = MeetingTime(
            days=parse_days(row["Meeting Days"]),
            start_time=parse_time(row["Time Begin"]),
            end_time=parse_time(row["Time End"]),
        )
        offerings.append(
            Offering(
                offering_id=f"{course_id}:REQ:{term}",
                course_id=course_id,
                section="REQ",
                term=term,
                title=str(row["Title"]).strip(),
                credits=int(row["Credits"]),
                meetings=(meeting,),
                source="Required CS Split",
                notes=None if pd.isna(row.get("Notes")) else str(row.get("Notes")).strip(),
            )
        )
    return offerings


def _build_courses(requirements: dict[str, Requirement], offerings_by_course: dict[str, list[Offering]]) -> dict[str, Course]:
    courses: dict[str, Course] = {}
    for course_id, requirement in requirements.items():
        subject, number = course_id.split()
        offerings = offerings_by_course.get(course_id, [])
        courses[course_id] = Course(
            course_id=course_id,
            subject=subject,
            number=number,
            title=requirement.title,
            credits=requirement.credits,
            priority=requirement.priority,
            prerequisites=tuple(DEFAULT_PREREQUISITES.get(course_id, [])),
            terms_offered=tuple(sorted({offering.term for offering in offerings})),
        )
    return courses


def _prefer_primary_sections(offerings_by_course: dict[str, list[Offering]]) -> dict[str, list[Offering]]:
    filtered: dict[str, list[Offering]] = {}
    for course_id, offerings in offerings_by_course.items():
        by_term: dict[str, list[Offering]] = defaultdict(list)
        for offering in offerings:
            by_term[offering.term].append(offering)
        normalized: list[Offering] = []
        for term_offerings in by_term.values():
            numeric = [offering for offering in term_offerings if offering.section.isdigit()]
            normalized.extend(numeric or term_offerings)
        filtered[course_id] = normalized
    return filtered
