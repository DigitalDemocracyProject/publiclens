"""Classify PublicLens question types for type-appropriate analytics."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple


LIKERT_KEYWORDS = (
    "strongly agree",
    "agree",
    "neutral",
    "disagree",
    "strongly disagree",
    "strongly oppose",
    "oppose",
    "neither agree nor disagree",
)

YES_NO_SET = {"yes", "no"}


def _option_texts(question_def: Dict[str, Any]) -> List[str]:
    texts: List[str] = []
    for answer in question_def.get("answers") or []:
        if isinstance(answer, dict) and answer.get("text") is not None:
            texts.append(str(answer["text"]).strip())
    return texts


def _is_numeric_scale(texts: List[str]) -> bool:
    if len(texts) < 2:
        return False
    numeric_values: List[float] = []
    for text in texts:
        cleaned = text.strip()
        if re.fullmatch(r"\d+(\.\d+)?", cleaned):
            numeric_values.append(float(cleaned))
            continue
        # Patterns like "1 - Poor", "5 - Excellent"
        match = re.match(r"^(\d+)\s*[-–:)]\s*", cleaned)
        if match:
            numeric_values.append(float(match.group(1)))
            continue
        return False
    return len(numeric_values) == len(texts)


def _looks_like_likert(texts: List[str]) -> bool:
    if len(texts) < 3:
        return False
    folded = [t.lower() for t in texts]
    hits = sum(1 for t in folded if any(k in t for k in LIKERT_KEYWORDS))
    return hits >= 3


def _looks_like_yes_no(texts: List[str]) -> bool:
    if len(texts) != 2:
        return False
    folded = {t.lower().strip() for t in texts}
    return folded == YES_NO_SET or folded <= {"yes", "no", "true", "false"}


def classify_question(question_def: Dict[str, Any]) -> Dict[str, Any]:
    """
    Returns analytics classification metadata.

    analysisCategory: single_choice | multiple_choice | likert | rating | yes_no | text | unknown
    displayType: human-readable label for UI (never raw technical type alone as heading)
    rawType: original Spring Boot type string
    """
    raw_type = (question_def.get("type") or "unknown").strip()
    raw_lower = raw_type.lower()
    texts = _option_texts(question_def)

    if raw_lower in {"text", "textarea", "open_text", "open", "short_text", "long_text"}:
        return {
            "rawType": raw_type,
            "analysisCategory": "text",
            "displayType": "Text response",
            "isMultiSelect": False,
            "supportsAverage": False,
        }

    if raw_lower in {"checkbox", "multiple_choice", "multiple-choice"}:
        return {
            "rawType": raw_type,
            "analysisCategory": "multiple_choice",
            "displayType": "Multiple choice",
            "isMultiSelect": True,
            "supportsAverage": False,
        }

    # radio / select / dropdown / unknown with options — refine by option content
    if _looks_like_yes_no(texts):
        return {
            "rawType": raw_type,
            "analysisCategory": "yes_no",
            "displayType": "Yes / No",
            "isMultiSelect": False,
            "supportsAverage": False,
        }

    if _is_numeric_scale(texts):
        return {
            "rawType": raw_type,
            "analysisCategory": "rating",
            "displayType": "Rating scale",
            "isMultiSelect": False,
            "supportsAverage": True,
        }

    if _looks_like_likert(texts):
        return {
            "rawType": raw_type,
            "analysisCategory": "likert",
            "displayType": "Likert scale",
            "isMultiSelect": False,
            "supportsAverage": True,
        }

    if raw_lower in {"radio", "select", "dropdown", "single_choice", "single-choice"}:
        return {
            "rawType": raw_type,
            "analysisCategory": "single_choice",
            "displayType": "Single choice",
            "isMultiSelect": False,
            "supportsAverage": False,
        }

    if texts:
        return {
            "rawType": raw_type,
            "analysisCategory": "single_choice",
            "displayType": "Single choice",
            "isMultiSelect": False,
            "supportsAverage": False,
        }

    return {
        "rawType": raw_type,
        "analysisCategory": "unknown",
        "displayType": "Question",
        "isMultiSelect": False,
        "supportsAverage": False,
    }


def likert_or_rating_scores(
    option_texts: List[str], analysis_category: str
) -> Dict[str, float]:
    """
    Map option display text → numeric score for average calculation.
    Likert: left-to-right ascending 1..N (or reverse if 'strongly agree' is first).
    Rating: parsed numeric values.
    """
    scores: Dict[str, float] = {}
    if not option_texts:
        return scores

    if analysis_category == "rating":
        for text in option_texts:
            cleaned = text.strip()
            if re.fullmatch(r"\d+(\.\d+)?", cleaned):
                scores[text] = float(cleaned)
                continue
            match = re.match(r"^(\d+)\s*[-–:)]\s*", cleaned)
            if match:
                scores[text] = float(match.group(1))
        return scores

    if analysis_category == "likert":
        n = len(option_texts)
        # If first option is strongly-agree-like, higher score = more agreement from left
        first = option_texts[0].lower()
        ascending = not any(token in first for token in ("strongly agree", "very effective", "excellent"))
        # PublicLens often lists Strongly agree first → assign high scores on the left
        if any(token in first for token in ("strongly agree", "very effective", "excellent", "yes")):
            ascending = False
        for idx, text in enumerate(option_texts):
            scores[text] = float(idx + 1) if ascending else float(n - idx)
        return scores

    return scores


def compute_average_score(
    distribution_counts: Dict[str, int],
    score_map: Dict[str, float],
) -> Optional[Tuple[float, float, float]]:
    """
    Returns (average, min_score, max_score) or None if insufficient data.
    """
    if not score_map:
        return None
    weighted = 0.0
    total = 0
    for label, count in distribution_counts.items():
        if label not in score_map or count <= 0:
            continue
        weighted += score_map[label] * count
        total += count
    if total <= 0:
        return None
    return (
        round(weighted / total, 2),
        min(score_map.values()),
        max(score_map.values()),
    )
