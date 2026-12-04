"""Backward-compatible re-export. Prefer SpringBootClient."""

from clients.spring_boot_client import SpringBootClient, get_user_responses_by_survey_id

__all__ = ["SpringBootClient", "get_user_responses_by_survey_id"]
