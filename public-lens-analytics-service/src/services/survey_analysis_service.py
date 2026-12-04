"""Orchestrates survey results analysis from Spring Boot data."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from clients.spring_boot_client import SpringBootClient
from core.exceptions import InvalidSurveyDataError
from core.logger import logger
from schemas.models import (
    AppliedFilters,
    FilterOptions,
    SurveyResultsResponse,
    SurveySummary,
)
from services.demographic_service import build_demographic_overview, extract_selected_answer_texts
from services.insight_service import describe_top_demographic_segments, generate_survey_key_insights
from services.question_analysis_service import analyze_question


def _normalize_filter_value(value: Optional[str]) -> Optional[str]:
    """Treat empty / 'All' as no filter."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() == "all":
        return None
    return text


class SurveyAnalysisService:
    def __init__(self, client: Optional[SpringBootClient] = None) -> None:
        self.client = client or SpringBootClient()

    def get_survey_results(
        self,
        survey_id: str,
        age_group: Optional[str] = None,
        gender: Optional[str] = None,
        district: Optional[str] = None,
    ) -> SurveyResultsResponse:
        if not survey_id or not str(survey_id).strip():
            raise InvalidSurveyDataError("surveyId is required")

        survey_id = str(survey_id).strip()
        age_filter = _normalize_filter_value(age_group)
        gender_filter = _normalize_filter_value(gender)
        district_filter = _normalize_filter_value(district)

        survey = self.client.get_survey_by_id(survey_id)
        all_responses = self.client.get_user_responses_by_survey_id(survey_id)

        warnings: List[str] = []
        questions = survey.get("questions") or []
        if not isinstance(questions, list):
            raise InvalidSurveyDataError("Survey payload missing questions list")

        if not all_responses:
            warnings.append("No user responses found for this survey.")

        # Filter options always come from the unfiltered population
        unfiltered_overview, all_demo_rows = build_demographic_overview(all_responses)
        filter_options = FilterOptions(
            ageGroups=[s.label for s in unfiltered_overview.ageGroups if s.label != "Unknown"],
            genders=[s.label for s in unfiltered_overview.genders if s.label != "Unknown"],
            districts=[s.label for s in unfiltered_overview.districts if s.label != "Unknown"],
        )

        filtered_pairs = [
            (response, row)
            for response, row in zip(all_responses, all_demo_rows)
            if self._row_matches_filters(row, age_filter, gender_filter, district_filter)
        ]
        responses = [pair[0] for pair in filtered_pairs]
        demographic_rows = [pair[1] for pair in filtered_pairs]

        filters_active = any([age_filter, gender_filter, district_filter])
        if filters_active and all_responses and not responses:
            warnings.append(
                "No respondents match the selected demographic filters."
            )
        elif filters_active:
            warnings.append(
                f"Showing {len(responses)} of {len(all_responses)} respondents "
                "matching the selected demographic filters."
            )

        overview, _ = build_demographic_overview(responses)

        # Prefer survey definition text/options; fall back to response-embedded questions
        question_defs = self._merge_question_definitions(questions, all_responses)

        question_results = [
            analyze_question(
                question_def=qdef,
                responses=responses,
                demographic_rows=demographic_rows,
            )
            for qdef in question_defs
        ]

        survey_name = survey.get("surveyName")
        description = survey.get("description")
        resolved_id = survey.get("id") or survey_id
        total_respondents = len(responses)
        total_questions = len(question_defs)

        summary = SurveySummary(
            surveyId=resolved_id,
            surveyName=survey_name,
            description=description,
            totalRespondents=total_respondents,
            totalQuestions=total_questions,
            responseRateNote=(
                "Each question reports its own answered/unanswered counts; "
                "respondents may skip individual questions."
            ),
        )

        key_insights = generate_survey_key_insights(
            total_respondents=total_respondents,
            question_results=question_results,
            demographic_overview_labels=describe_top_demographic_segments(overview),
        )

        applied = AppliedFilters(
            ageGroup=age_filter,
            gender=gender_filter,
            district=district_filter,
        )

        return SurveyResultsResponse(
            surveyId=resolved_id,
            surveyName=survey_name,
            description=description,
            totalRespondents=total_respondents,
            totalQuestions=total_questions,
            demographicOverview=overview,
            questionResults=question_results,
            warnings=warnings,
            surveySummary=summary,
            overallDemographics=overview,
            keyInsights=key_insights,
            matchedRespondents=total_respondents,
            unfilteredTotalRespondents=len(all_responses),
            appliedFilters=applied,
            filterOptions=filter_options,
        )

    @staticmethod
    def _row_matches_filters(
        row: Dict[str, str],
        age_filter: Optional[str],
        gender_filter: Optional[str],
        district_filter: Optional[str],
    ) -> bool:
        if age_filter and row.get("ageGroup") != age_filter:
            return False
        if gender_filter and row.get("gender") != gender_filter:
            return False
        if district_filter and row.get("district") != district_filter:
            return False
        return True

    def get_crosstab_analysis(self, survey_id: str) -> List[Dict[str, Any]]:
        """
        Legacy crosstab payload used by the existing Angular analysis-viewer.
        Built from live Spring Boot responses (no hardcoded survey data).
        """
        survey_id = str(survey_id).strip()
        responses = self.client.get_user_responses_by_survey_id(survey_id)
        # Prefer official question text from survey when available
        try:
            survey = self.client.get_survey_by_id(survey_id)
        except Exception as exc:  # noqa: BLE001 — crosstab can proceed with response text
            logger.warning("Could not load survey definition for crosstabs: %s", exc)
            survey = {}

        question_text_map: Dict[str, str] = {}
        for q in (survey.get("questions") or []) + (survey.get("demographics") or []):
            if isinstance(q, dict) and q.get("questionId"):
                question_text_map[q["questionId"]] = q.get("text") or q["questionId"]

        processed_rows: List[Dict[str, Any]] = []
        for response in responses:
            row: Dict[str, Any] = {}
            all_questions = list(response.get("demographics") or []) + list(
                response.get("userAnswers") or []
            )
            for question in all_questions:
                if not isinstance(question, dict):
                    continue
                q_id = question.get("questionId")
                if not q_id:
                    continue
                q_text = question.get("text")
                if q_id not in question_text_map and q_text:
                    question_text_map[q_id] = q_text
                texts = extract_selected_answer_texts(question)
                row[q_id] = texts[0] if texts else None
            processed_rows.append(row)

        df = pd.DataFrame(processed_rows)
        if df.empty:
            return []

        demographic_cols = [col for col in df.columns if str(col).startswith("d")]
        question_cols = [col for col in df.columns if str(col).startswith("q")]

        analysis: List[Dict[str, Any]] = []
        for q_col in question_cols:
            sub_head = f"CROSSTABS FOR QUESTION: {question_text_map.get(q_col, q_col)}"
            tables = []
            for d_col in demographic_cols:
                title = (
                    f"{question_text_map.get(d_col, d_col)} (vs) "
                    f"{question_text_map.get(q_col, q_col)}"
                )
                try:
                    crosstab = pd.crosstab(
                        df[d_col],
                        df[q_col],
                        margins=True,
                        margins_name="Totals",
                        normalize="index",
                    )
                    data = crosstab.values.tolist()
                    for i in range(len(data)):
                        for j in range(len(data[i])):
                            value = data[i][j]
                            if value is None or (isinstance(value, float) and value != value):
                                data[i][j] = None
                            else:
                                data[i][j] = f"{value * 100}%"
                    tables.append(
                        {
                            "subtitle": title,
                            "table": {
                                "index": crosstab.index.tolist(),
                                "columns": crosstab.columns.tolist(),
                                "data": data,
                            },
                        }
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.warning(
                        "Could not generate crosstab for %s vs %s: %s", d_col, q_col, exc
                    )
            analysis.append({"title": sub_head, "tables": tables})
        return analysis

    @staticmethod
    def _merge_question_definitions(
        survey_questions: List[Dict[str, Any]],
        responses: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Use survey definition as source of truth for question text/options.
        Append any answer-only questions found in responses that are missing
        from the survey definition (should be rare).
        """
        ordered: List[Dict[str, Any]] = []
        seen = set()

        for question in survey_questions:
            if not isinstance(question, dict):
                continue
            qid = question.get("questionId")
            if not qid or qid in seen:
                continue
            seen.add(qid)
            ordered.append(question)

        for response in responses:
            for question in response.get("userAnswers") or []:
                if not isinstance(question, dict):
                    continue
                qid = question.get("questionId")
                if not qid or qid in seen:
                    continue
                seen.add(qid)
                # Response answers are selections only — keep as best-effort definition
                text = (question.get("text") or "").strip() or "Untitled question"
                ordered.append(
                    {
                        "questionId": qid,
                        "text": text,
                        "type": question.get("type") or "unknown",
                        "answers": [],
                    }
                )
        return ordered


def analyze_survey_data(survey_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """Backward-compatible entrypoint for the legacy /analyze route."""
    if not survey_id:
        raise InvalidSurveyDataError("surveyId query parameter is required")
    return SurveyAnalysisService().get_crosstab_analysis(survey_id)
