/** Mirrors Spring Boot SurveySummaryInfo. */
export interface SurveySummaryInfo {
  id: string;
  surveyName: string;
  description?: string | null;
  /** ISO-8601 instant from Mongo ObjectId timestamp. */
  createdAt?: string | null;
}
