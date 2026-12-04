from typing import Any, Dict, List, Optional

import requests

from config import HTTP_TIMEOUT_SECONDS, SPRING_BOOT_API_URL
from core.exceptions import (
    InvalidSurveyDataError,
    SpringBootUnavailableError,
    SurveyNotFoundError,
)
from core.logger import logger


class SpringBootClient:
    """HTTP client for PublicLens Spring Boot REST APIs (no direct Mongo access)."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.base_url = (base_url or SPRING_BOOT_API_URL).rstrip("/")
        self.timeout = timeout if timeout is not None else HTTP_TIMEOUT_SECONDS
        self.session = session or requests.Session()

    def get_survey_by_id(self, survey_id: str) -> Dict[str, Any]:
        """GET /api/v1/survey/{id} → SurveyInfo."""
        url = f"{self.base_url}/api/v1/survey/{survey_id}"
        return self._get_json(url, survey_id=survey_id, expect_list=False)

    def get_user_responses_by_survey_id(self, survey_id: str) -> List[Dict[str, Any]]:
        """GET /api/v1/user-response/get-by-survey-id/{surveyId} → List[UserResponseInfo]."""
        url = f"{self.base_url}/api/v1/user-response/get-by-survey-id/{survey_id}"
        data = self._get_json(url, survey_id=survey_id, expect_list=True)
        if not isinstance(data, list):
            raise InvalidSurveyDataError(
                f"Expected a list of user responses for survey {survey_id}"
            )
        return data

    def _get_json(
        self, url: str, survey_id: str, expect_list: bool
    ) -> Any:
        logger.info("Fetching Spring Boot resource: %s", url)
        try:
            response = self.session.get(url, timeout=self.timeout)
        except requests.RequestException as exc:
            logger.error("Spring Boot unavailable at %s: %s", url, exc)
            raise SpringBootUnavailableError(
                f"Unable to reach Spring Boot API at {self.base_url}"
            ) from exc

        if response.status_code == 404:
            raise SurveyNotFoundError(f"Survey not found: {survey_id}")

        if response.status_code >= 400:
            logger.error(
                "Spring Boot error %s for %s: %s",
                response.status_code,
                url,
                response.text[:500],
            )
            # Spring Boot survey service uses ErrorMessage.SURVEY_NOT_FOUND
            if response.status_code == 500 and "SURVEY_NOT_FOUND" in (response.text or ""):
                raise SurveyNotFoundError(f"Survey not found: {survey_id}")
            raise SpringBootUnavailableError(
                f"Spring Boot returned HTTP {response.status_code} for survey {survey_id}"
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise InvalidSurveyDataError(
                f"Invalid JSON from Spring Boot for survey {survey_id}"
            ) from exc

        if expect_list and not isinstance(payload, list):
            raise InvalidSurveyDataError(
                f"Expected JSON array from {url}, got {type(payload).__name__}"
            )
        if not expect_list and not isinstance(payload, dict):
            raise InvalidSurveyDataError(
                f"Expected JSON object from {url}, got {type(payload).__name__}"
            )
        return payload


# Backward-compatible helper used by older call sites / tests
def get_user_responses_by_survey_id(survey_id: str) -> List[Dict[str, Any]]:
    return SpringBootClient().get_user_responses_by_survey_id(survey_id)
