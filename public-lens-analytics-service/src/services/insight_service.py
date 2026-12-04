"""Generate data-backed insights only — never invent findings."""

from __future__ import annotations

from typing import Dict, List, Optional

from schemas.models import (
    AnswerDistributionItem,
    DemographicGroupAnswerBreakdown,
    DemographicOverview,
    QuestionResult,
    TextAnswerSummary,
)


def _agree_disagree_insight(distribution: List[AnswerDistributionItem]) -> Optional[str]:
    agree_tokens = ("agree", "strongly agree")
    disagree_tokens = ("disagree", "oppose", "strongly oppose", "strongly disagree")

    agree = 0.0
    disagree = 0.0
    for item in distribution:
        text = (item.answerText or "").strip().lower()
        if any(token == text or token in text for token in agree_tokens) and "disagree" not in text:
            agree += item.percentage
        if any(token in text for token in disagree_tokens):
            disagree += item.percentage

    if agree <= 0 and disagree <= 0:
        return None
    return (
        f"{round(agree, 1)}% of answered responses express agreement and "
        f"{round(disagree, 1)}% express disagreement/opposition."
    )


def _significant_demographic_differences(
    groups: List[DemographicGroupAnswerBreakdown],
    dimension_name: str,
    min_group_size: int = 3,
) -> Optional[str]:
    """
    Flag a notable difference when the leading answer share differs by >= 25pp
    between two groups that each have enough answered responses.
    Requires min_group_size to avoid over-interpreting tiny samples.
    """
    candidates = []
    for group in groups:
        if group.answeredInGroup < min_group_size or not group.answerDistribution:
            continue
        top = max(group.answerDistribution, key=lambda item: item.percentage)
        candidates.append(
            (group.groupLabel, top.answerText, top.percentage, group.answeredInGroup)
        )

    if len(candidates) < 2:
        return None

    candidates.sort(key=lambda row: row[2], reverse=True)
    high = candidates[0]
    low = candidates[-1]
    gap = high[2] - low[2]
    if gap < 25:
        return None

    return (
        f"Among {dimension_name}, '{high[0]}' most often chose '{high[1]}' "
        f"({high[2]}%, n={high[3]}) versus '{low[0]}' at {low[2]}% for '{low[1]}' "
        f"(n={low[3]}). Sample sizes are small; interpret with caution."
        if min(high[3], low[3]) < 10
        else (
            f"Among {dimension_name}, '{high[0]}' most often chose '{high[1]}' "
            f"({high[2]}%, n={high[3]}) versus '{low[0]}' at {low[2]}% for '{low[1]}' "
            f"(n={low[3]})."
        )
    )


def generate_question_insights(
    *,
    question_type: str,
    analysis_category: str,
    total_responses: int,
    unanswered_count: int,
    total_respondents: int,
    distribution: List[AnswerDistributionItem],
    most_common: Optional[str],
    least_common: Optional[str],
    text_summary: Optional[TextAnswerSummary],
    average_score: Optional[float],
    score_min: Optional[float],
    score_max: Optional[float],
    age_groups: List[DemographicGroupAnswerBreakdown],
    districts: List[DemographicGroupAnswerBreakdown],
    genders: List[DemographicGroupAnswerBreakdown],
) -> List[str]:
    insights: List[str] = []

    if total_respondents == 0:
        insights.append("Insufficient data: no respondents are available for this survey.")
        return insights

    if total_responses == 0:
        insights.append("Insufficient data: no answers were submitted for this question.")
        return insights

    if total_respondents < 3:
        insights.append(
            f"Limited sample: only {total_respondents} respondent(s). "
            "Percentages may be unstable."
        )

    answered_pct = (
        round((total_responses / total_respondents) * 100.0, 1) if total_respondents else 0.0
    )
    insights.append(
        f"{total_responses} of {total_respondents} respondents answered this question "
        f"({answered_pct}%)."
    )

    if unanswered_count > 0:
        unanswered_pct = round((unanswered_count / total_respondents) * 100.0, 1)
        msg = (
            f"{unanswered_count} respondent(s) left this question unanswered "
            f"({unanswered_pct}%)."
        )
        if unanswered_pct >= 30:
            msg = f"High unanswered rate: {msg}"
        insights.append(msg)

    if analysis_category == "text":
        if text_summary and text_summary.totalTextResponses > 0:
            insights.append(
                f"{text_summary.uniqueResponses} unique text response(s) among "
                f"{text_summary.totalTextResponses} text answer(s)."
            )
            for theme in (text_summary.recurringThemes or [])[:3]:
                label = theme.get("theme") or theme.get("text")
                count = theme.get("count")
                if label and count:
                    insights.append(f"Recurring exact response '{label}' appeared {count} time(s).")
            if not text_summary.recurringThemes:
                insights.append("No recurring identical text responses were found.")
        return insights

    if most_common and distribution:
        top = max(distribution, key=lambda item: item.count)
        insights.append(
            f"Most popular answer: '{most_common}' "
            f"({top.count} of {total_responses} answered, {top.percentage}%)."
        )

    if least_common and distribution and len([i for i in distribution if i.count > 0]) > 1:
        bottom = min(
            (item for item in distribution if item.count > 0),
            key=lambda item: item.count,
            default=None,
        )
        if bottom and bottom.answerText != most_common:
            insights.append(
                f"Least selected answer (excluding zero-count options): "
                f"'{bottom.answerText}' ({bottom.count}, {bottom.percentage}%)."
            )

    if analysis_category == "multiple_choice":
        insights.append(
            "This is a multiple-choice question; option percentages are based on answered "
            "respondents and may sum to more than 100%."
        )

    if average_score is not None and score_min is not None and score_max is not None:
        insights.append(
            f"Average scale score: {average_score} "
            f"(scale {score_min}–{score_max}, based on answered responses)."
        )

    if analysis_category in {"likert", "yes_no"}:
        agree_insight = _agree_disagree_insight(distribution)
        if agree_insight:
            insights.append(agree_insight)

    if analysis_category == "yes_no" and distribution:
        yes_item = next(
            (i for i in distribution if (i.answerText or "").strip().lower() == "yes"),
            None,
        )
        no_item = next(
            (i for i in distribution if (i.answerText or "").strip().lower() == "no"),
            None,
        )
        if yes_item and no_item:
            insights.append(
                f"Yes: {yes_item.percentage}% ({yes_item.count}); "
                f"No: {no_item.percentage}% ({no_item.count})."
            )

    for dim_name, groups in (
        ("age groups", age_groups),
        ("districts", districts),
        ("genders", genders),
    ):
        diff = _significant_demographic_differences(groups, dim_name)
        if diff:
            insights.append(diff)

    return insights


def generate_survey_key_insights(
    *,
    total_respondents: int,
    question_results: List[QuestionResult],
    demographic_overview_labels: Dict[str, str],
) -> List[str]:
    """Survey-level factual summary derived from question analytics."""
    insights: List[str] = []
    if total_respondents == 0:
        insights.append("Insufficient data: this survey has no respondents yet.")
        return insights

    insights.append(f"Survey has {total_respondents} respondent(s) and {len(question_results)} question(s).")

    if total_respondents < 5:
        insights.append(
            "Overall sample size is small; demographic comparisons should be treated cautiously."
        )

    # Highest unanswered question
    with_answers = [q for q in question_results if q.totalRespondents > 0]
    if with_answers:
        highest_unanswered = max(with_answers, key=lambda q: q.unansweredCount)
        if highest_unanswered.unansweredCount > 0:
            rate = safe_rate(highest_unanswered.unansweredCount, highest_unanswered.totalRespondents)
            insights.append(
                f"Highest unanswered rate: '{highest_unanswered.displayTitle}' "
                f"({highest_unanswered.unansweredCount} unanswered, {rate}%)."
            )

        # Most polarizing / popular single-choice style
        choice_qs = [
            q
            for q in question_results
            if q.analysisCategory in {"single_choice", "likert", "yes_no", "rating"}
            and q.mostCommonAnswer
            and q.answeredCount > 0
        ]
        if choice_qs:
            top_q = max(
                choice_qs,
                key=lambda q: next(
                    (a.percentage for a in q.answerDistribution if a.answerText == q.mostCommonAnswer),
                    0.0,
                ),
            )
            top_pct = next(
                (
                    a.percentage
                    for a in top_q.answerDistribution
                    if a.answerText == top_q.mostCommonAnswer
                ),
                0.0,
            )
            insights.append(
                f"Strongest majority answer: '{top_q.mostCommonAnswer}' on "
                f"'{top_q.displayTitle}' ({top_pct}% of answered responses)."
            )

    for key, label in demographic_overview_labels.items():
        if label:
            insights.append(label)

    return insights


def safe_rate(part: int, whole: int) -> float:
    if whole <= 0:
        return 0.0
    return round((part / whole) * 100.0, 1)


def describe_top_demographic_segments(overview: DemographicOverview) -> Dict[str, str]:
    """Build short factual demographic notes for survey-level insights."""
    notes: Dict[str, str] = {}

    def top_segment(segments, dimension: str) -> Optional[str]:
        if not segments:
            return None
        top = max(segments, key=lambda s: s.count)
        if top.count <= 0:
            return None
        return (
            f"Largest {dimension} group: '{top.label}' "
            f"({top.count} respondents, {top.percentage}%)."
        )

    age_note = top_segment(overview.ageGroups, "age")
    gender_note = top_segment(overview.genders, "gender")
    district_note = top_segment(overview.districts, "district")
    if age_note:
        notes["age"] = age_note
    if gender_note:
        notes["gender"] = gender_note
    if district_note:
        notes["district"] = district_note
    return notes
