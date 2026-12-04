from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AnswerOption(BaseModel):
    answerId: Optional[str] = None
    text: str


class AnswerDistributionItem(BaseModel):
    """Chart-ready answer row. `answer` mirrors `answerText` for dashboard consumers."""

    answerId: Optional[str] = None
    answerText: str
    answer: str  # display alias of answerText
    count: int
    percentage: float


class TextAnswerSummary(BaseModel):
    totalTextResponses: int = 0
    uniqueResponses: int = 0
    recurringThemes: List[Dict[str, Any]] = Field(default_factory=list)
    sampleResponses: List[str] = Field(default_factory=list)


class ChartSeries(BaseModel):
    """Structured series suitable for Angular Chart.js charts."""

    chartType: str
    labels: List[str] = Field(default_factory=list)
    datasets: List[Dict[str, Any]] = Field(default_factory=list)
    valueUnit: Optional[str] = None  # e.g. "count" | "percentage"


class DemographicSegment(BaseModel):
    label: str
    count: int
    percentage: float


class DemographicOverview(BaseModel):
    ageGroups: List[DemographicSegment] = Field(default_factory=list)
    districts: List[DemographicSegment] = Field(default_factory=list)
    genders: List[DemographicSegment] = Field(default_factory=list)
    charts: Dict[str, ChartSeries] = Field(default_factory=dict)


class DemographicGroupAnswerBreakdown(BaseModel):
    groupLabel: str
    groupName: str  # alias of groupLabel for dashboard naming
    totalInGroup: int
    totalRespondents: int  # alias of totalInGroup
    answeredInGroup: int
    answeredCount: int  # alias of answeredInGroup
    unansweredCount: int = 0
    answerDistribution: List[AnswerDistributionItem] = Field(default_factory=list)


class DemographicComparison(BaseModel):
    """One demographic dimension comparison for a question."""

    demographicType: str  # ageGroup | gender | district
    groups: List[DemographicGroupAnswerBreakdown] = Field(default_factory=list)


class DemographicBreakdown(BaseModel):
    ageGroups: List[DemographicGroupAnswerBreakdown] = Field(default_factory=list)
    districts: List[DemographicGroupAnswerBreakdown] = Field(default_factory=list)
    genders: List[DemographicGroupAnswerBreakdown] = Field(default_factory=list)
    comparisons: List[DemographicComparison] = Field(default_factory=list)
    charts: Dict[str, ChartSeries] = Field(default_factory=dict)


class QuestionResult(BaseModel):
    # Internal linking id — not for display headings
    questionId: str
    # Display fields
    questionText: str
    displayTitle: str
    questionType: str  # raw Spring Boot type (e.g. radio) — for logic, not headings
    analysisCategory: str  # single_choice | multiple_choice | likert | rating | yes_no | text
    displayType: str  # human-readable type label for UI badges
    availableOptions: List[AnswerOption] = Field(default_factory=list)

    totalRespondents: int
    answeredCount: int
    totalResponses: int  # alias of answeredCount (Angular-compatible)
    unansweredCount: int

    percentageBasis: str = "answered_respondents"
    percentageNote: Optional[str] = None

    answerDistribution: List[AnswerDistributionItem] = Field(default_factory=list)
    mostCommonAnswer: Optional[str] = None
    leastCommonAnswer: Optional[str] = None

    averageScore: Optional[float] = None
    scoreScaleMin: Optional[float] = None
    scoreScaleMax: Optional[float] = None

    textSummary: Optional[TextAnswerSummary] = None
    insights: List[str] = Field(default_factory=list)
    recommendedCharts: List[str] = Field(default_factory=list)
    demographicBreakdown: DemographicBreakdown = Field(default_factory=DemographicBreakdown)
    charts: Dict[str, ChartSeries] = Field(default_factory=dict)


class SurveySummary(BaseModel):
    surveyId: str
    surveyName: Optional[str] = None
    description: Optional[str] = None
    totalRespondents: int
    totalQuestions: int
    responseRateNote: Optional[str] = None


class AppliedFilters(BaseModel):
    """Active demographic filters (None / All = no filter on that dimension)."""

    ageGroup: Optional[str] = None
    gender: Optional[str] = None
    district: Optional[str] = None


class FilterOptions(BaseModel):
    """Available filter values derived from actual respondent demographics."""

    ageGroups: List[str] = Field(default_factory=list)
    genders: List[str] = Field(default_factory=list)
    districts: List[str] = Field(default_factory=list)


class SurveyResultsResponse(BaseModel):
    # Flat Angular-compatible fields (existing consumers)
    surveyId: str
    surveyName: Optional[str] = None
    description: Optional[str] = None
    totalRespondents: int
    totalQuestions: int
    demographicOverview: DemographicOverview
    questionResults: List[QuestionResult] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

    # Explicit dashboard sections (same data, clearer grouping)
    surveySummary: Optional[SurveySummary] = None
    overallDemographics: Optional[DemographicOverview] = None
    keyInsights: List[str] = Field(default_factory=list)

    # Demographic filter metadata (dashboard)
    matchedRespondents: Optional[int] = None
    unfilteredTotalRespondents: Optional[int] = None
    appliedFilters: Optional[AppliedFilters] = None
    filterOptions: Optional[FilterOptions] = None
