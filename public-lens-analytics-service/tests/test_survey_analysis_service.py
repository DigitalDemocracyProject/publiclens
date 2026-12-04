import pytest

from clients.spring_boot_client import SpringBootClient
from core.exceptions import SpringBootUnavailableError, SurveyNotFoundError
from services.survey_analysis_service import SurveyAnalysisService
from tests.fixtures import TEST_RESPONSES, TEST_SURVEY, TEST_SURVEY_ID
from tests.test_spring_boot_client import FakeResponse, FakeSession


def _service_with_mocks(survey=TEST_SURVEY, responses=TEST_RESPONSES, survey_id=TEST_SURVEY_ID):
    base = "http://spring.test"
    session = FakeSession(
        {
            f"{base}/api/v1/survey/{survey_id}": FakeResponse(200, survey),
            f"{base}/api/v1/user-response/get-by-survey-id/{survey_id}": FakeResponse(
                200, responses
            ),
        }
    )
    return SurveyAnalysisService(client=SpringBootClient(base_url=base, session=session))


def test_full_results_pipeline_uses_actual_question_text():
    result = _service_with_mocks().get_survey_results(TEST_SURVEY_ID)
    assert result.surveyId == TEST_SURVEY_ID
    assert result.surveyName.startswith("TEST DATA")
    assert result.totalRespondents == 5
    assert result.totalQuestions == 3

    assert result.surveySummary is not None
    assert result.surveySummary.totalRespondents == 5
    assert result.overallDemographics is not None
    assert result.keyInsights

    q1 = next(q for q in result.questionResults if q.questionId == "q1")
    assert q1.questionText == "TEST DATA: Do you support policy X?"
    assert q1.displayTitle == q1.questionText
    assert q1.mostCommonAnswer == "Strongly agree"
    assert q1.charts["answerDistributionPie"].chartType == "donut"
    assert "ageGroupsStackedBar" in q1.demographicBreakdown.charts
    assert not any("userId" in insight.lower() for insight in q1.insights)
    assert "ageGroupsDonut" in result.demographicOverview.charts


def test_empty_survey_responses_warning():
    result = _service_with_mocks(responses=[]).get_survey_results(TEST_SURVEY_ID)
    assert result.totalRespondents == 0
    assert result.warnings
    assert result.questionResults[0].totalResponses == 0


def test_api_failure_propagates():
    base = "http://spring.test"
    session = FakeSession(
        {
            f"{base}/api/v1/survey/{TEST_SURVEY_ID}": FakeResponse(404, text="missing"),
        }
    )
    service = SurveyAnalysisService(
        client=SpringBootClient(base_url=base, session=session)
    )
    with pytest.raises(SurveyNotFoundError):
        service.get_survey_results(TEST_SURVEY_ID)


def test_crosstab_legacy_output_shape():
    analysis = _service_with_mocks().get_crosstab_analysis(TEST_SURVEY_ID)
    assert isinstance(analysis, list)
    assert analysis
    assert "title" in analysis[0]
    assert "tables" in analysis[0]


def test_connection_error_on_results():
    import requests

    base = "http://spring.test"
    session = FakeSession(
        {f"{base}/api/v1/survey/{TEST_SURVEY_ID}": requests.Timeout("timeout")}
    )
    service = SurveyAnalysisService(
        client=SpringBootClient(base_url=base, session=session)
    )
    with pytest.raises(SpringBootUnavailableError):
        service.get_survey_results(TEST_SURVEY_ID)
