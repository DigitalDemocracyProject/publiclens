"""Demographic extraction and grouping from PublicLens UserResponseInfo payloads."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Tuple

from config import (
    AGE_GROUP_BUCKETS,
    AGE_QUESTION_IDS,
    DISTRICT_QUESTION_IDS,
    GENDER_QUESTION_IDS,
)
from schemas.models import ChartSeries, DemographicOverview, DemographicSegment


def _safe_percent(part: int, whole: int) -> float:
    if whole <= 0:
        return 0.0
    return round((part / whole) * 100.0, 2)


def _normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip())


def normalize_district_name(value: Optional[str]) -> str:
    if not value or not str(value).strip():
        return "Unknown"
    text = _normalize_whitespace(str(value))
    # Title-case common Sri Lankan district names while preserving accents if any
    return text[:1].upper() + text[1:] if text else "Unknown"


def normalize_gender_label(value: Optional[str]) -> str:
    if not value or not str(value).strip():
        return "Unknown"
    return _normalize_whitespace(str(value))


def _fold_age_text(value: str) -> str:
    """Normalize dashes/spaces for age-label matching."""
    text = unicodedata.normalize("NFKC", value)
    text = text.replace("–", "-").replace("—", "-").replace("−", "-")
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def map_age_to_bucket(raw_age: Optional[str]) -> str:
    """
    Map actual demographic answer text to canonical analytics buckets.
    Uses PublicLens labels such as '18 – 24 years', '65 years and older'.
    """
    if not raw_age or not str(raw_age).strip():
        return "Unknown"

    folded = _fold_age_text(str(raw_age))

    rules: List[Tuple[re.Pattern[str], str]] = [
        (re.compile(r"under\s*18|below\s*18|<\s*18"), "Under 18"),
        (re.compile(r"18\s*-\s*24"), "18–24"),
        (re.compile(r"25\s*-\s*34"), "25–34"),
        (re.compile(r"35\s*-\s*44"), "35–44"),
        (re.compile(r"45\s*-\s*54"), "45–54"),
        (re.compile(r"55\s*-\s*64"), "55–64"),
        (re.compile(r"65\s*(years)?\s*(and|&|\+)\s*(above|older|over)?|65\s*\+|over\s*65"), "65 and above"),
    ]
    for pattern, bucket in rules:
        if pattern.search(folded):
            return bucket
    return "Unknown"


def _question_text_hints(question: Dict[str, Any]) -> Tuple[bool, bool, bool]:
    text = (question.get("text") or "").lower()
    is_age = "age" in text
    is_gender = "gender" in text
    is_district = "district" in text
    return is_age, is_gender, is_district


def classify_demographic_question(question: Dict[str, Any]) -> Optional[str]:
    """Return 'age' | 'gender' | 'district' | None based on questionId / text."""
    qid = (question.get("questionId") or "").strip()
    if qid in AGE_QUESTION_IDS:
        return "age"
    if qid in GENDER_QUESTION_IDS:
        return "gender"
    if qid in DISTRICT_QUESTION_IDS:
        return "district"

    is_age, is_gender, is_district = _question_text_hints(question)
    if is_age and not is_gender and not is_district:
        return "age"
    if is_gender:
        return "gender"
    if is_district:
        return "district"
    return None


def extract_selected_answer_texts(question: Optional[Dict[str, Any]]) -> List[str]:
    if not question:
        return []
    answers = question.get("answers") or []
    texts: List[str] = []
    for answer in answers:
        if not isinstance(answer, dict):
            continue
        text = answer.get("text")
        if text is not None and str(text).strip():
            texts.append(str(text).strip())
    return texts


def extract_respondent_demographics(response: Dict[str, Any]) -> Dict[str, str]:
    """
    Extract age/gender/district labels for one respondent.
    Never returns userId or other PII.
    """
    result = {"ageGroup": "Unknown", "gender": "Unknown", "district": "Unknown"}
    for question in response.get("demographics") or []:
        if not isinstance(question, dict):
            continue
        kind = classify_demographic_question(question)
        texts = extract_selected_answer_texts(question)
        raw = texts[0] if texts else None
        if kind == "age":
            result["ageGroup"] = map_age_to_bucket(raw)
        elif kind == "gender":
            result["gender"] = normalize_gender_label(raw)
        elif kind == "district":
            result["district"] = normalize_district_name(raw)
    return result


def build_segment_list(
    counter: Counter, total: int, preferred_order: Optional[Iterable[str]] = None
) -> List[DemographicSegment]:
    if preferred_order:
        ordered = list(preferred_order)
        labels = [label for label in ordered if counter.get(label, 0) > 0]
        extras = [label for label in counter.keys() if label not in labels]
        labels.extend(sorted(extras, key=lambda item: (-counter[item], item)))
    else:
        labels = [label for label, _ in counter.most_common()]

    return [
        DemographicSegment(
            label=label,
            count=int(counter.get(label, 0)),
            percentage=_safe_percent(int(counter.get(label, 0)), total),
        )
        for label in labels
    ]


def build_demographic_overview(
    responses: List[Dict[str, Any]],
) -> Tuple[DemographicOverview, List[Dict[str, str]]]:
    """
    Returns overview plus per-respondent demographic rows (no PII).
    """
    rows: List[Dict[str, str]] = [
        extract_respondent_demographics(response) for response in responses
    ]
    total = len(rows)
    age_counter: Counter = Counter(row["ageGroup"] for row in rows)
    gender_counter: Counter = Counter(row["gender"] for row in rows)
    district_counter: Counter = Counter(row["district"] for row in rows)

    age_groups = build_segment_list(age_counter, total, AGE_GROUP_BUCKETS)
    genders = build_segment_list(gender_counter, total)
    districts = build_segment_list(district_counter, total)

    overview = DemographicOverview(
        ageGroups=age_groups,
        genders=genders,
        districts=districts,
        charts={
            "ageGroupsDonut": _segments_to_donut(age_groups, "Age groups"),
            "gendersDonut": _segments_to_donut(genders, "Gender"),
            "districtsHorizontalBar": _segments_to_bar(districts, "Districts"),
        },
    )
    return overview, rows


def _segments_to_donut(segments: List[DemographicSegment], label: str) -> ChartSeries:
    return ChartSeries(
        chartType="donut",
        labels=[s.label for s in segments],
        datasets=[{"label": label, "data": [s.count for s in segments]}],
        valueUnit="count",
    )


def _segments_to_bar(segments: List[DemographicSegment], label: str) -> ChartSeries:
    return ChartSeries(
        chartType="horizontal_bar",
        labels=[s.label for s in segments],
        datasets=[{"label": label, "data": [s.count for s in segments]}],
        valueUnit="count",
    )
