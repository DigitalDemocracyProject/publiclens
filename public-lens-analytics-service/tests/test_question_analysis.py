from services.demographic_service import build_demographic_overview
from services.question_analysis_service import analyze_question
from tests.fixtures import TEST_RESPONSES, TEST_SURVEY


def _analyze(question_id: str):
    question = next(q for q in TEST_SURVEY["questions"] if q["questionId"] == question_id)
    _, demo_rows = build_demographic_overview(TEST_RESPONSES)
    return analyze_question(
        question_def=question,
        responses=TEST_RESPONSES,
        demographic_rows=demo_rows,
    )


def test_radio_answer_percentages_and_matching():
    result = _analyze("q1")
    assert result.questionId == "q1"
    assert result.displayTitle.startswith("TEST DATA:")
    assert result.questionText == result.displayTitle
    assert result.questionType == "radio"
    assert result.analysisCategory == "likert"
    assert result.displayType == "Likert scale"
    assert result.answeredCount == 5
    assert result.totalResponses == 5
    assert result.totalRespondents == 5
    assert result.unansweredCount == 0
    assert result.averageScore is not None

    by_text = {item.answerText: item for item in result.answerDistribution}
    assert by_text["Strongly agree"].count == 2
    assert by_text["Strongly agree"].percentage == 40.0
    assert by_text["Strongly agree"].answer == "Strongly agree"
    assert by_text["Oppose"].count == 1
    assert by_text["Neutral"].count == 1
    assert by_text["Agree"].count == 1
    # Available option with zero selections still present
    assert by_text["Strongly oppose"].count == 0
    assert result.mostCommonAnswer == "Strongly agree"
    assert "answerDistributionDonut" in result.charts
    assert "donut" in result.recommendedCharts or "horizontal_bar" in result.recommendedCharts


def test_checkbox_multi_select_percentages_use_answered_denominator():
    result = _analyze("q2")
    assert result.questionType == "checkbox"
    assert result.analysisCategory == "multiple_choice"
    assert result.answeredCount == 4  # one respondent skipped q2
    assert result.percentageNote is not None
    by_text = {item.answerText: item for item in result.answerDistribution}
    # Selections: Economy x2, Education x2, Health x2 among 4 answered → 50% each
    assert by_text["Economy"].count == 2
    assert by_text["Education"].count == 2
    assert by_text["Health"].count == 2
    assert by_text["Economy"].percentage == 50.0
    # Sum of option percentages can exceed 100% for multi-select
    total_pct = sum(item.percentage for item in result.answerDistribution)
    assert total_pct > 100.0


def test_text_question_themes_not_invented():
    result = _analyze("q3")
    assert result.analysisCategory == "text"
    assert result.displayType == "Text response"
    assert result.answeredCount == 3
    assert result.unansweredCount == 2
    assert result.textSummary is not None
    assert result.textSummary.totalTextResponses == 3
    assert result.textSummary.uniqueResponses == 2
    themes = {t["theme"]: t["count"] for t in result.textSummary.recurringThemes}
    assert themes["Need better schools"] == 2
    assert "Focus on healthcare" not in themes  # appears once — not a theme


def test_age_group_answer_comparison():
    result = _analyze("q1")
    age_groups = {g.groupLabel: g for g in result.demographicBreakdown.ageGroups}
    young = age_groups["18–24"]
    assert young.groupName == "18–24"
    assert young.answeredCount == 2
    assert young.unansweredCount == 0
    young_dist = {i.answerText: i.percentage for i in young.answerDistribution}
    assert young_dist["Strongly agree"] == 100.0

    older = age_groups["35–44"]
    older_answers = {i.answerText for i in older.answerDistribution if i.count > 0}
    assert "Oppose" in older_answers
    assert "Agree" in older_answers

    comparisons = {c.demographicType: c for c in result.demographicBreakdown.comparisons}
    assert "ageGroup" in comparisons
    assert "gender" in comparisons
    assert "district" in comparisons


def test_district_and_gender_comparisons():
    result = _analyze("q1")
    districts = {g.groupLabel: g for g in result.demographicBreakdown.districts}
    assert districts["Colombo"].answeredInGroup == 2
    colombo = {i.answerText: i.count for i in districts["Colombo"].answerDistribution}
    assert colombo["Strongly agree"] == 2

    genders = {g.groupLabel: g for g in result.demographicBreakdown.genders}
    assert genders["Male"].answeredInGroup == 2
    assert genders["Female"].answeredInGroup == 2
    assert genders["Unknown"].answeredInGroup == 1


def test_display_title_never_falls_back_to_question_id():
    result = analyze_question(
        question_def={"questionId": "q99", "type": "radio", "answers": [{"answerId": "a1", "text": "Yes"}, {"answerId": "a2", "text": "No"}]},
        responses=[],
        demographic_rows=[],
    )
    assert result.displayTitle == "Untitled question"
    assert result.questionText == "Untitled question"
    assert result.questionId == "q99"
    assert result.analysisCategory == "yes_no"


def test_empty_responses():
    question = TEST_SURVEY["questions"][0]
    result = analyze_question(
        question_def=question,
        responses=[],
        demographic_rows=[],
    )
    assert result.answeredCount == 0
    assert result.unansweredCount == 0
    assert result.mostCommonAnswer is None
    assert any("Insufficient data" in insight for insight in result.insights)


def test_no_technical_labels_as_answer_headings():
    result = _analyze("q1")
    for item in result.answerDistribution:
        assert not item.answerText.startswith("q1_")
        assert item.answer == item.answerText
