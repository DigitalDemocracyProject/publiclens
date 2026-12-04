import { Injectable } from '@angular/core';
import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError, shareReplay } from 'rxjs/operators';
import { environment } from '../environments/environment';
import { SurveyResultsResponse } from './shared/models/survey-results.model';

export interface AnalyticsFilters {
  ageGroup?: string | null;
  gender?: string | null;
  district?: string | null;
}

@Injectable({
  providedIn: 'root',
})
export class AnalyticsService {
  private readonly baseUrl = environment.analyticsApiUrl.replace(/\/$/, '');
  private cache = new Map<string, Observable<SurveyResultsResponse>>();

  constructor(private readonly http: HttpClient) {}

  /**
   * Full survey analytics for charts and insights.
   * GET /api/v1/survey-analyzer/{surveyId}/results
   * Optional demographic filters are applied server-side in FastAPI.
   */
  getSurveyResults(
    surveyId: string,
    filters: AnalyticsFilters = {},
  ): Observable<SurveyResultsResponse> {
    const id = (surveyId || '').trim();
    if (!id) {
      return throwError(() => new Error('surveyId is required'));
    }

    const cacheKey = this.cacheKey(id, filters);
    const cached = this.cache.get(cacheKey);
    if (cached) {
      return cached;
    }

    let params = new HttpParams();
    const age = this.normalizeFilter(filters.ageGroup);
    const gender = this.normalizeFilter(filters.gender);
    const district = this.normalizeFilter(filters.district);
    if (age) {
      params = params.set('ageGroup', age);
    }
    if (gender) {
      params = params.set('gender', gender);
    }
    if (district) {
      params = params.set('district', district);
    }

    // No shareReplay: Results uses switchMap; caching completed responses is enough
    // via a short-lived map entry after success would risk stale overlapping emits.
    const request$ = this.http
      .get<SurveyResultsResponse>(
        `${this.baseUrl}/api/v1/survey-analyzer/${encodeURIComponent(id)}/results`,
        { params },
      )
      .pipe(
        catchError((err: HttpErrorResponse) => {
          this.cache.delete(cacheKey);
          return throwError(() => this.toUserError(err));
        }),
        shareReplay({ bufferSize: 1, refCount: false }),
      );

    this.cache.set(cacheKey, request$);
    return request$;
  }

  /** Clears cached analytics so the next call hits the network. */
  invalidate(surveyId?: string): void {
    if (!surveyId) {
      this.cache.clear();
      return;
    }
    const prefix = `${surveyId.trim()}|`;
    for (const key of [...this.cache.keys()]) {
      if (key === surveyId.trim() || key.startsWith(prefix)) {
        this.cache.delete(key);
      }
    }
  }

  private cacheKey(surveyId: string, filters: AnalyticsFilters): string {
    return [
      surveyId,
      this.normalizeFilter(filters.ageGroup) || 'All',
      this.normalizeFilter(filters.gender) || 'All',
      this.normalizeFilter(filters.district) || 'All',
    ].join('|');
  }

  private normalizeFilter(value?: string | null): string | null {
    if (value == null) {
      return null;
    }
    const text = String(value).trim();
    if (!text || text.toLowerCase() === 'all') {
      return null;
    }
    return text;
  }

  private toUserError(err: HttpErrorResponse): Error {
    if (err.status === 0) {
      return new Error(
        'Analytics service is unavailable. Confirm FastAPI is running and CORS allows this origin.',
      );
    }
    if (err.status === 404) {
      return new Error(this.detail(err) || 'Survey not found.');
    }
    if (err.status === 400) {
      return new Error(this.detail(err) || 'Invalid survey data.');
    }
    if (err.status === 503) {
      return new Error(
        this.detail(err) ||
          'Spring Boot survey service is unavailable. Analytics cannot load responses.',
      );
    }
    return new Error(
      this.detail(err) || `Failed to load analytics (HTTP ${err.status || 'unknown'}).`,
    );
  }

  private detail(err: HttpErrorResponse): string {
    const body = err.error;
    if (typeof body === 'string' && body.trim()) {
      return body;
    }
    if (body && typeof body === 'object' && typeof body.detail === 'string') {
      return body.detail;
    }
    return '';
  }
}
