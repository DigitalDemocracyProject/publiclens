class AnalyticsError(Exception):
    """Base analytics service error."""


class SpringBootUnavailableError(AnalyticsError):
    """Spring Boot API could not be reached or returned a transport error."""


class SurveyNotFoundError(AnalyticsError):
    """Survey ID was not found in Spring Boot."""


class InvalidSurveyDataError(AnalyticsError):
    """Unexpected or invalid payload structure from Spring Boot."""
