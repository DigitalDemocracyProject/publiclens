/** Mirrors FastAPI SurveyResultsResponse and nested schemas. */

export interface AnswerOption {
  answerId?: string | null;
  text: string;
}

export interface AnswerDistributionItem {
  answerId?: string | null;
  answerText: string;
  /** Display alias of answerText from the analytics service. */
  answer?: string;
  count: number;
  percentage: number;
}

export interface TextAnswerSummary {
  totalTextResponses: number;
  uniqueResponses: number;
  recurringThemes: Array<{ theme?: string; count?: number; [key: string]: unknown }>;
  sampleResponses: string[];
}

export interface ChartSeries {
  chartType: string;
  labels: string[];
  datasets: Array<{
    label?: string;
    data: number[];
    [key: string]: unknown;
  }>;
  valueUnit?: string | null;
}

export interface DemographicSegment {
  label: string;
  count: number;
  percentage: number;
}

export interface DemographicOverview {
  ageGroups: DemographicSegment[];
  districts: DemographicSegment[];
  genders: DemographicSegment[];
  charts?: Record<string, ChartSeries>;
}

export interface DemographicGroupAnswerBreakdown {
  groupLabel: string;
  groupName?: string;
  totalInGroup: number;
  totalRespondents?: number;
  answeredInGroup: number;
  answeredCount?: number;
  unansweredCount?: number;
  answerDistribution: AnswerDistributionItem[];
}

export interface DemographicComparison {
  demographicType: string;
  groups: DemographicGroupAnswerBreakdown[];
}

export interface DemographicBreakdown {
  ageGroups: DemographicGroupAnswerBreakdown[];
  districts: DemographicGroupAnswerBreakdown[];
  genders: DemographicGroupAnswerBreakdown[];
  comparisons?: DemographicComparison[];
  charts: Record<string, ChartSeries>;
}

export type AnalysisCategory =
  | 'single_choice'
  | 'multiple_choice'
  | 'likert'
  | 'rating'
  | 'yes_no'
  | 'text'
  | 'unknown'
  | string;

export interface QuestionResult {
  questionId: string;
  questionText: string;
  displayTitle?: string;
  questionType: string;
  analysisCategory?: AnalysisCategory;
  displayType?: string;
  availableOptions: AnswerOption[];
  totalRespondents?: number;
  answeredCount?: number;
  totalResponses: number;
  unansweredCount: number;
  percentageBasis?: string;
  percentageNote?: string | null;
  answerDistribution: AnswerDistributionItem[];
  mostCommonAnswer?: string | null;
  leastCommonAnswer?: string | null;
  averageScore?: number | null;
  scoreScaleMin?: number | null;
  scoreScaleMax?: number | null;
  textSummary?: TextAnswerSummary | null;
  insights: string[];
  recommendedCharts?: string[];
  demographicBreakdown: DemographicBreakdown;
  charts: Record<string, ChartSeries>;
}

export interface SurveySummary {
  surveyId: string;
  surveyName?: string | null;
  description?: string | null;
  totalRespondents: number;
  totalQuestions: number;
  responseRateNote?: string | null;
}

export interface AppliedFilters {
  ageGroup?: string | null;
  gender?: string | null;
  district?: string | null;
}

export interface FilterOptions {
  ageGroups: string[];
  genders: string[];
  districts: string[];
}

export interface SurveyResultsResponse {
  surveyId: string;
  surveyName?: string | null;
  description?: string | null;
  totalRespondents: number;
  totalQuestions: number;
  demographicOverview: DemographicOverview;
  questionResults: QuestionResult[];
  warnings: string[];
  surveySummary?: SurveySummary | null;
  overallDemographics?: DemographicOverview | null;
  keyInsights?: string[];
  matchedRespondents?: number | null;
  unfilteredTotalRespondents?: number | null;
  appliedFilters?: AppliedFilters | null;
  filterOptions?: FilterOptions | null;
}

export type DemographicDim = 'age' | 'district' | 'gender';
