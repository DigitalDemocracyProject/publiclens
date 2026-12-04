import json

import pytest
import requests

from clients.spring_boot_client import SpringBootClient
from core.exceptions import (
    InvalidSurveyDataError,
    SpringBootUnavailableError,
    SurveyNotFoundError,
)
from tests.fixtures import TEST_RESPONSES, TEST_SURVEY, TEST_SURVEY_ID


class FakeResponse:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text if text else (json.dumps(payload) if payload is not None else "")

    def json(self):
        if self._payload is None:
            raise ValueError("No JSON")
        return self._payload


class FakeSession:
    def __init__(self, mapping):
        self.mapping = mapping

    def get(self, url, timeout=None):
        if url not in self.mapping:
            raise requests.ConnectionError(f"No mock for {url}")
        entry = self.mapping[url]
        if isinstance(entry, Exception):
            raise entry
        return entry


def test_get_survey_and_responses_success():
    base = "http://spring.test"
    session = FakeSession(
        {
            f"{base}/api/v1/survey/{TEST_SURVEY_ID}": FakeResponse(200, TEST_SURVEY),
            f"{base}/api/v1/user-response/get-by-survey-id/{TEST_SURVEY_ID}": FakeResponse(
                200, TEST_RESPONSES
            ),
        }
    )
    client = SpringBootClient(base_url=base, session=session)
    survey = client.get_survey_by_id(TEST_SURVEY_ID)
    responses = client.get_user_responses_by_survey_id(TEST_SURVEY_ID)
    assert survey["surveyName"].startswith("TEST DATA")
    assert len(responses) == 5


def test_survey_not_found_404():
    base = "http://spring.test"
    session = FakeSession(
        {f"{base}/api/v1/survey/missing": FakeResponse(404, text="not found")}
    )
    client = SpringBootClient(base_url=base, session=session)
    with pytest.raises(SurveyNotFoundError):
        client.get_survey_by_id("missing")


def test_spring_boot_unavailable():
    base = "http://spring.test"
    session = FakeSession(
        {
            f"{base}/api/v1/survey/{TEST_SURVEY_ID}": requests.ConnectionError(
                "down"
            )
        }
    )
    client = SpringBootClient(base_url=base, session=session)
    with pytest.raises(SpringBootUnavailableError):
        client.get_survey_by_id(TEST_SURVEY_ID)


def test_invalid_json_structure():
    base = "http://spring.test"
    session = FakeSession(
        {
            f"{base}/api/v1/user-response/get-by-survey-id/{TEST_SURVEY_ID}": FakeResponse(
                200, {"not": "a list"}
            )
        }
    )
    client = SpringBootClient(base_url=base, session=session)
    with pytest.raises(InvalidSurveyDataError):
        client.get_user_responses_by_survey_id(TEST_SURVEY_ID)
