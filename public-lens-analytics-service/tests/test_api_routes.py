from fastapi.testclient import TestClient

from clients.spring_boot_client import SpringBootClient
from main import app
from services.survey_analysis_service import SurveyAnalysisService
from tests.fixtures import TEST_RESPONSES, TEST_SURVEY, TEST_SURVEY_ID
from tests.test_spring_boot_client import FakeResponse, FakeSession


def test_results_endpoint(monkeypatch):
    base = "http://spring.test"
    session = FakeSession(
        {
            f"{base}/api/v1/survey/{TEST_SURVEY_ID}": FakeResponse(200, TEST_SURVEY),
            f"{base}/api/v1/user-response/get-by-survey-id/{TEST_SURVEY_ID}": FakeResponse(
                200, TEST_RESPONSES
            ),
        }
    )

    def fake_service():
        return SurveyAnalysisService(
            client=SpringBootClient(base_url=base, session=session)
        )

    monkeypatch.setattr(
        "api.routes.SurveyAnalysisService",
        lambda: fake_service(),
    )

    client = TestClient(app)
    response = client.get(f"/api/v1/survey-analyzer/{TEST_SURVEY_ID}/results")
    assert response.status_code == 200
    body = response.json()
    assert body["surveyId"] == TEST_SURVEY_ID
    assert body["totalRespondents"] == 5
    assert len(body["questionResults"]) == 3
    assert "demographicOverview" in body
    assert body["unfilteredTotalRespondents"] == 5
    assert body["matchedRespondents"] == 5
    assert "filterOptions" in body


def test_results_endpoint_with_filters(monkeypatch):
    base = "http://spring.test"
    session = FakeSession(
        {
            f"{base}/api/v1/survey/{TEST_SURVEY_ID}": FakeResponse(200, TEST_SURVEY),
            f"{base}/api/v1/user-response/get-by-survey-id/{TEST_SURVEY_ID}": FakeResponse(
                200, TEST_RESPONSES
            ),
        }
    )

    monkeypatch.setattr(
        "api.routes.SurveyAnalysisService",
        lambda: SurveyAnalysisService(
            client=SpringBootClient(base_url=base, session=session)
        ),
    )

    client = TestClient(app)
    response = client.get(
        f"/api/v1/survey-analyzer/{TEST_SURVEY_ID}/results",
        params={"gender": "Female"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["unfilteredTotalRespondents"] == 5
    assert body["matchedRespondents"] == body["totalRespondents"]
    assert body["totalRespondents"] < 5
    assert body["appliedFilters"]["gender"] == "Female"
    assert body["filterOptions"] is not None


def test_analyze_requires_survey_id():
    client = TestClient(app)
    response = client.get("/api/v1/survey-analyzer/analyze")
    assert response.status_code == 422


def test_analyze_endpoint(monkeypatch):
    base = "http://spring.test"
    session = FakeSession(
        {
            f"{base}/api/v1/survey/{TEST_SURVEY_ID}": FakeResponse(200, TEST_SURVEY),
            f"{base}/api/v1/user-response/get-by-survey-id/{TEST_SURVEY_ID}": FakeResponse(
                200, TEST_RESPONSES
            ),
        }
    )
    monkeypatch.setattr(
        "api.routes.SurveyAnalysisService",
        lambda: SurveyAnalysisService(
            client=SpringBootClient(base_url=base, session=session)
        ),
    )
    client = TestClient(app)
    response = client.get(
        f"/api/v1/survey-analyzer/analyze?surveyId={TEST_SURVEY_ID}"
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_health():
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}
