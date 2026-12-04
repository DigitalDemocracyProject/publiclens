import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { CrosstabResult } from './survey-analysis.model';
import { environment } from '../environments/environment';

@Injectable({
  providedIn: 'root',
})
export class SurveyService {
  private readonly baseUrl = environment.analyticsApiUrl.replace(/\/$/, '');

  constructor(private readonly http: HttpClient) {}

  /**
   * Legacy crosstab payload for analysis-viewer.
   * GET /api/v1/survey-analyzer/analyze?surveyId=
   */
  getAnalysisResults(
    surveyId: string = environment.defaultSurveyId,
  ): Observable<CrosstabResult[]> {
    const params = new HttpParams().set('surveyId', surveyId);
    return this.http.get<CrosstabResult[]>(
      `${this.baseUrl}/api/v1/survey-analyzer/analyze`,
      { params },
    );
  }
}
