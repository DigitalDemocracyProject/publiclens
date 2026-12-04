"""Per-question answer analysis and demographic comparison charts."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional

from schemas.models import (
    AnswerDistributionItem,
    AnswerOption,
    ChartSeries,
    DemographicBreakdown,
    DemographicComparison,
    DemographicGroupAnswerBreakdown,
    QuestionResult,
    TextAnswerSummary,
)
from services.insight_service import generate_question_insights
from services.question_type_classifier import (
    classify_question,
    compute_average_score,
    likert_or_rating_scores,
)


def safe_percent(part: int, whole: int) -> float:
    if whole <= 0:
        return 0.0
    return round((part / whole) * 100.0, 2)


def is_text_category(category: str) -> bool:
    return category == "text"


def extract_answer_selections(
    question_payload: Optional[Dict[str, Any]],
) -> List[Dict[str, Optional[str]]]:
    """Return selected answers as {answerId, text} from a response question object."""
    if not question_payload:
        return []
    answers = question_payload.get("answers") or []
    selections: List[Dict[str, Optional[str]]] = []
    for answer in answers:
        if not isinstance(answer, dict):
            continue
        text = answer.get("text")
        answer_id = answer.get("answerId")
        if (text is None or not str(text).strip()) and not answer_id:
            continue
        # Never use answerId alone as display text when text is missing
        display = str(text).strip() if text is not None and str(text).strip() else "Unlabelled answer"
        selections.append({"answerId": answer_id, "text": display})
    return selections


def _option_key(answer_id: Optional[str], text: str) -> str:
    return answer_id or text


def _display_question_text(question_def: Dict[str, Any]) -> str:
    text = (question_def.get("text") or "").strip()
    if text:
        return text
    return "Untitled question"


def build_distribution(
    counts: Counter,
    option_meta: Dict[str, Dict[str, Optional[str]]],
    denominator: int,
    include_zero_options: bool = True,
) -> List[AnswerDistributionItem]:
    if include_zero_options:
        keys = list(option_meta.keys())
        for key in counts.keys():
            if key not in keys:
                keys.append(key)
    else:
        keys = [key for key, _ in counts.most_common()]

    items: List[AnswerDistributionItem] = []
    for key in keys:
        meta = option_meta.get(key, {"answerId": None, "text": key})
        label = meta.get("text") or key
        # Never surface raw technical ids as answer labels when text exists in meta
        if label and str(label).startswith(("q", "d")) and "_" in str(label) and meta.get("text"):
            label = meta["text"]
        count = int(counts.get(key, 0))
        text = str(label)
        items.append(
            AnswerDistributionItem(
                answerId=meta.get("answerId"),
                answerText=text,
                answer=text,
                count=count,
                percentage=safe_percent(count, denominator),
            )
        )
    return items


def summarize_text_answers(texts: List[str]) -> TextAnswerSummary:
    cleaned = [t.strip() for t in texts if t and t.strip()]
    counter = Counter(cleaned)
    themes = [
        {"theme": text, "count": count}
        for text, count in counter.most_common()
        if count >= 2
    ]
    samples: List[str] = []
    for text, _ in counter.most_common():
        samples.append(text)
        if len(samples) >= 5:
            break
    return TextAnswerSummary(
        totalTextResponses=len(cleaned),
        uniqueResponses=len(counter),
        recurringThemes=themes,
        sampleResponses=samples,
    )


def _build_pie_chart(distribution: List[AnswerDistributionItem]) -> ChartSeries:
    return ChartSeries(
        chartType="donut",
        labels=[item.answerText for item in distribution],
        datasets=[{"label": "Responses", "data": [item.count for item in distribution]}],
        valueUnit="count",
    )


def _build_bar_chart(distribution: List[AnswerDistributionItem]) -> ChartSeries:
    return ChartSeries(
        chartType="horizontal_bar",
        labels=[item.answerText for item in distribution],
        datasets=[{"label": "Count", "data": [item.count for item in distribution]}],
        valueUnit="count",
    )


def _build_stacked_demographic_chart(
    groups: List[DemographicGroupAnswerBreakdown],
    answer_labels: List[str],
) -> ChartSeries:
    datasets = []
    for answer_label in answer_labels:
        data = []
        for group in groups:
            match = next(
                (item for item in group.answerDistribution if item.answerText == answer_label),
                None,
            )
            data.append(match.percentage if match else 0.0)
        datasets.append({"label": answer_label, "data": data})

    return ChartSeries(
        chartType="stacked_bar",
        labels=[group.groupLabel for group in groups],
        datasets=datasets,
        valueUnit="percentage",
    )


def _group_answer_breakdown(
    *,
    group_label: str,
    respondent_indices: List[int],
    per_respondent_selections: List[List[Dict[str, Optional[str]]]],
    option_meta: Dict[str, Dict[str, Optional[str]]],
    analysis_category: str,
    include_zero_options: bool,
) -> DemographicGroupAnswerBreakdown:
    total_in_group = len(respondent_indices)
    counts: Counter = Counter()
    answered = 0

    for idx in respondent_indices:
        selections = per_respondent_selections[idx]
        if not selections:
            continue
        answered += 1
        if is_text_category(analysis_category):
            for selection in selections:
                text = selection.get("text") or ""
                if text:
                    counts[text] += 1
                    option_meta.setdefault(text, {"answerId": None, "text": text})
        else:
            for selection in selections:
                key = _option_key(selection.get("answerId"), selection.get("text") or "")
                if key not in option_meta:
                    option_meta[key] = {
                        "answerId": selection.get("answerId"),
                        "text": selection.get("text"),
                    }
                counts[key] += 1

    # Percentages always use answered respondents in the group as denominator
    # so multi-select option rates can sum to > 100%.
    denominator = answered
    distribution = build_distribution(
        counts,
        option_meta,
        denominator,
        include_zero_options=include_zero_options and not is_text_category(analysis_category),
    )
    if not include_zero_options:
        distribution = [item for item in distribution if item.count > 0]

    return DemographicGroupAnswerBreakdown(
        groupLabel=group_label,
        groupName=group_label,
        totalInGroup=total_in_group,
        totalRespondents=total_in_group,
        answeredInGroup=answered,
        answeredCount=answered,
        unansweredCount=max(total_in_group - answered, 0),
        answerDistribution=distribution,
    )


def _recommended_charts(category: str) -> List[str]:
    if category == "text":
        return ["summary_cards"]
    if category == "multiple_choice":
        return ["horizontal_bar", "grouped_bar"]
    if category in {"likert", "rating"}:
        return ["horizontal_bar", "donut", "summary_cards"]
    if category == "yes_no":
        return ["donut", "horizontal_bar"]
    return ["donut", "horizontal_bar", "stacked_bar"]


def analyze_question(
    *,
    question_def: Dict[str, Any],
    responses: List[Dict[str, Any]],
    demographic_rows: List[Dict[str, str]],
) -> QuestionResult:
    classification = classify_question(question_def)
    analysis_category = classification["analysisCategory"]
    display_type = classification["displayType"]
    raw_type = classification["rawType"]

    question_id = question_def.get("questionId") or ""
    question_text = _display_question_text(question_def)

    option_meta: Dict[str, Dict[str, Optional[str]]] = {}
    available_options: List[AnswerOption] = []
    option_texts_in_order: List[str] = []
    for answer in question_def.get("answers") or []:
        if not isinstance(answer, dict):
            continue
        answer_id = answer.get("answerId")
        text = answer.get("text")
        if text is None and answer_id is None:
            continue
        text_str = str(text).strip() if text is not None and str(text).strip() else "Unlabelled answer"
        key = _option_key(answer_id, text_str)
        option_meta[key] = {"answerId": answer_id, "text": text_str}
        available_options.append(AnswerOption(answerId=answer_id, text=text_str))
        option_texts_in_order.append(text_str)

    per_respondent_selections: List[List[Dict[str, Optional[str]]]] = []
    overall_counts: Counter = Counter()
    text_values: List[str] = []
    answered_count = 0

    for response in responses:
        answer_map = {
            (q.get("questionId") or ""): q
            for q in (response.get("userAnswers") or [])
            if isinstance(q, dict)
        }
        selections = extract_answer_selections(answer_map.get(question_id))
        per_respondent_selections.append(selections)

        if not selections:
            continue

        answered_count += 1
        if is_text_category(analysis_category):
            for selection in selections:
                text = selection.get("text") or ""
                if text:
                    text_values.append(text)
                    overall_counts[text] += 1
                    option_meta.setdefault(text, {"answerId": None, "text": text})
        else:
            for selection in selections:
                key = _option_key(selection.get("answerId"), selection.get("text") or "")
                if key not in option_meta:
                    option_meta[key] = {
                        "answerId": selection.get("answerId"),
                        "text": selection.get("text"),
                    }
                overall_counts[key] += 1

    total_respondents = len(responses)
    unanswered_count = total_respondents - answered_count

    # Denominator = answered respondents so multi-select % can exceed 100% in total
    denominator = answered_count
    percentage_note = None
    if analysis_category == "multiple_choice":
        percentage_note = (
            "Percentages are share of respondents who answered this question and selected "
            "each option. Because multiple options can be selected, percentages may sum to "
            "more than 100%."
        )

    include_zeros = not is_text_category(analysis_category) and bool(available_options)
    distribution = build_distribution(
        overall_counts,
        option_meta,
        denominator,
        include_zero_options=include_zeros,
    )

    positive = [item for item in distribution if item.count > 0]
    most_common = max(positive, key=lambda item: item.count).answerText if positive else None
    least_common = min(positive, key=lambda item: item.count).answerText if positive else None

    score_map = likert_or_rating_scores(option_texts_in_order, analysis_category)
    count_by_text = {item.answerText: item.count for item in distribution}
    average_payload = compute_average_score(count_by_text, score_map)
    average_score = average_payload[0] if average_payload else None
    score_min = average_payload[1] if average_payload else None
    score_max = average_payload[2] if average_payload else None

    text_summary = (
        summarize_text_answers(text_values) if is_text_category(analysis_category) else None
    )

    age_index: Dict[str, List[int]] = defaultdict(list)
    gender_index: Dict[str, List[int]] = defaultdict(list)
    district_index: Dict[str, List[int]] = defaultdict(list)
    for idx, demo in enumerate(demographic_rows):
        age_index[demo.get("ageGroup", "Unknown")].append(idx)
        gender_index[demo.get("gender", "Unknown")].append(idx)
        district_index[demo.get("district", "Unknown")].append(idx)

    def build_groups(index_map: Dict[str, List[int]]) -> List[DemographicGroupAnswerBreakdown]:
        groups: List[DemographicGroupAnswerBreakdown] = []
        for label, indices in sorted(
            index_map.items(), key=lambda pair: (-len(pair[1]), pair[0])
        ):
            meta_copy = {k: dict(v) for k, v in option_meta.items()}
            groups.append(
                _group_answer_breakdown(
                    group_label=label,
                    respondent_indices=indices,
                    per_respondent_selections=per_respondent_selections,
                    option_meta=meta_copy,
                    analysis_category=analysis_category,
                    include_zero_options=False,
                )
            )
        return groups

    age_groups = build_groups(age_index)
    genders = build_groups(gender_index)
    districts = build_groups(district_index)

    answer_labels_for_stack = (
        [opt.text for opt in available_options]
        if available_options
        else [item.answerText for item in distribution if item.count > 0]
    )

    demo_charts: Dict[str, ChartSeries] = {}
    if not is_text_category(analysis_category) and answer_labels_for_stack:
        demo_charts["ageGroupsStackedBar"] = _build_stacked_demographic_chart(
            age_groups, answer_labels_for_stack
        )
        demo_charts["gendersStackedBar"] = _build_stacked_demographic_chart(
            genders, answer_labels_for_stack
        )
        demo_charts["districtsStackedBar"] = _build_stacked_demographic_chart(
            districts, answer_labels_for_stack
        )
        demo_charts["districtsHorizontalBar"] = ChartSeries(
            chartType="horizontal_bar",
            labels=[g.groupLabel for g in districts],
            datasets=[
                {
                    "label": "Respondents in group",
                    "data": [g.totalInGroup for g in districts],
                }
            ],
            valueUnit="count",
        )

    charts: Dict[str, ChartSeries] = {}
    if not is_text_category(analysis_category) and distribution:
        charts["answerDistributionDonut"] = _build_pie_chart(distribution)
        charts["answerDistributionPie"] = _build_pie_chart(distribution)  # Angular alias
        charts["answerDistributionBar"] = _build_bar_chart(distribution)
        charts["answerDistributionHorizontalBar"] = _build_bar_chart(distribution)

    comparisons = [
        DemographicComparison(demographicType="ageGroup", groups=age_groups),
        DemographicComparison(demographicType="gender", groups=genders),
        DemographicComparison(demographicType="district", groups=districts),
    ]

    insights = generate_question_insights(
        question_type=raw_type,
        analysis_category=analysis_category,
        total_responses=answered_count,
        unanswered_count=unanswered_count,
        total_respondents=total_respondents,
        distribution=distribution,
        most_common=most_common,
        least_common=least_common,
        text_summary=text_summary,
        average_score=average_score,
        score_min=score_min,
        score_max=score_max,
        age_groups=age_groups,
        districts=districts,
        genders=genders,
    )

    return QuestionResult(
        questionId=question_id,
        questionText=question_text,
        displayTitle=question_text,
        questionType=raw_type,
        analysisCategory=analysis_category,
        displayType=display_type,
        availableOptions=available_options,
        totalRespondents=total_respondents,
        answeredCount=answered_count,
        totalResponses=answered_count,
        unansweredCount=unanswered_count,
        percentageBasis="answered_respondents",
        percentageNote=percentage_note,
        answerDistribution=distribution,
        mostCommonAnswer=most_common,
        leastCommonAnswer=least_common,
        averageScore=average_score,
        scoreScaleMin=score_min,
        scoreScaleMax=score_max,
        textSummary=text_summary,
        insights=insights,
        recommendedCharts=_recommended_charts(analysis_category),
        demographicBreakdown=DemographicBreakdown(
            ageGroups=age_groups,
            districts=districts,
            genders=genders,
            comparisons=comparisons,
            charts=demo_charts,
        ),
        charts=charts,
    )
