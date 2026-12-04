import math
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from fastapi.encoders import jsonable_encoder

from core.exceptions import (
    InvalidSurveyDataError,
    SpringBootUnavailableError,
    SurveyNotFoundError,
)
from core.logger import logger
from services.survey_analysis_service import SurveyAnalysisService

router = APIRouter()


def _sanitize(obj: Any) -> Any:
    """Recursively convert non-JSON floats and replace NaN/Inf with None."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize(v) for v in obj]
    return obj


def _raise_http(exc: Exception) -> None:
    if isinstance(exc, SurveyNotFoundError):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if isinstance(exc, InvalidSurveyDataError):
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if isinstance(exc, SpringBootUnavailableError):
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    logger.exception("Unexpected analytics error")
    raise HTTPException(status_code=500, detail="Internal analytics error") from exc


@router.get("/analyze")
def analyze_survey(
    surveyId: str = Query(..., description="Survey ID to analyse"),
):
    """
    Legacy crosstab analysis used by the existing analysis-viewer.
    Built from live Spring Boot responses (no hardcoded survey ID/data).
    """
    try:
        result = SurveyAnalysisService().get_crosstab_analysis(surveyId)
        return _sanitize(jsonable_encoder(result))
    except (SurveyNotFoundError, InvalidSurveyDataError, SpringBootUnavailableError) as exc:
        _raise_http(exc)


@router.get("/{survey_id}/results")
def get_survey_results(
    survey_id: str,
    ageGroup: str | None = Query(
        None,
        description="Filter by age-group bucket (e.g. 25–34). Omit or 'All' for no filter.",
    ),
    gender: str | None = Query(
        None,
        description="Filter by gender label. Omit or 'All' for no filter.",
    ),
    district: str | None = Query(
        None,
        description="Filter by district. Omit or 'All' for no filter.",
    ),
):
    """
    Comprehensive survey results for Angular charts:
    questions, answer distributions, insights, and demographic comparisons.

    Optional demographic filters are applied in the analytics service against
    live Spring Boot response data (combined filters supported).
    """
    try:
        result = SurveyAnalysisService().get_survey_results(
            survey_id,
            age_group=ageGroup,
            gender=gender,
            district=district,
        )
        return _sanitize(jsonable_encoder(result))
    except (SurveyNotFoundError, InvalidSurveyDataError, SpringBootUnavailableError) as exc:
        _raise_http(exc)
