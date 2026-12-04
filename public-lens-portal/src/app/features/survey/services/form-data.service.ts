import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of } from 'rxjs';
import { environment } from '../../../../environments/environment';
import { AuthService } from '../../../auth.service';
import { MySurveyAnswersResponse } from '../../../shared/models/my-survey-answers.model';
import { SurveySummaryInfo } from '../../../shared/models/survey-summary.model';

@Injectable({
  providedIn: 'root'
})
export class FormDataService {

  private readonly API_URL = environment.surveyApiUrl.replace(/\/$/, '');
  private readonly auth = inject(AuthService);

  constructor(private http: HttpClient) {}

  submitResponses(responsePayload: any): Observable<any> {
    const headers = new HttpHeaders({
      'Content-Type': 'application/json'
    });

    return this.http.post<any>(
      `${this.API_URL}/user-response`,
      responsePayload,
      { headers }
    );
  }

  /**
   * Logged-in user's selected answer option IDs for one survey.
   * Sends Cognito Bearer token; returns empty payload when logged out / unauthorized.
   */
  getMySurveyAnswers(surveyId: string): Observable<MySurveyAnswersResponse> {
    const id = (surveyId || '').trim();
    const empty: MySurveyAnswersResponse = {
      surveyId: id,
      hasResponse: false,
      answers: [],
    };
    if (!id || !this.auth.isLoggedIn()) {
      return of(empty);
    }
    const token = this.auth.getBearerToken();
    if (!token) {
      return of(empty);
    }
    const headers = new HttpHeaders({
      Authorization: `Bearer ${token}`,
    });
    return this.http
      .get<MySurveyAnswersResponse>(
        `${this.API_URL}/user-response/me/${encodeURIComponent(id)}`,
        { headers },
      )
      .pipe(catchError(() => of(empty)));
  }

  /** All surveys, newest first (Spring Boot sorts by ObjectId createdAt). */
  getSurveys(): Observable<SurveySummaryInfo[]> {
    return this.http.get<SurveySummaryInfo[]>(`${this.API_URL}/survey`).pipe(
      map((list) => this.sortNewestFirst(list || [])),
    );
  }

  /** Full survey definition for the participation form. */
  getSurvey(surveyId: string): Observable<any> {
    const id = (surveyId || '').trim();
    return this.http.get<any>(`${this.API_URL}/survey/${encodeURIComponent(id)}`);
  }

  /** @deprecated Prefer getSurvey(id). Kept for callers that still use the default. */
  getFormData(): Observable<any> {
    return this.getSurvey(environment.defaultSurveyId);
  }

  private sortNewestFirst(list: SurveySummaryInfo[]): SurveySummaryInfo[] {
    return [...list].sort((a, b) => {
      const ta = a.createdAt ? Date.parse(a.createdAt) : 0;
      const tb = b.createdAt ? Date.parse(b.createdAt) : 0;
      return tb - ta;
    });
  }
}
