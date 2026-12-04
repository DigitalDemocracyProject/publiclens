import {
  Component,
  HostListener,
  OnDestroy,
  PLATFORM_ID,
  afterNextRender,
  computed,
  inject,
  signal,
} from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import {
  Subject,
  Subscription,
  catchError,
  debounceTime,
  distinctUntilChanged,
  of,
  switchMap,
  tap,
} from 'rxjs';
import { AnalyticsService } from '../../../../analytics.service';
import { AuthService } from '../../../../auth.service';
import { FormDataService } from '../../../survey/services/form-data.service';
import { SurveySummaryInfo } from '../../../../shared/models/survey-summary.model';
import {
  ChartSeries,
  DemographicDim,
  DemographicOverview,
  DemographicSegment,
  FilterOptions,
  QuestionResult,
  SurveyResultsResponse,
} from '../../../../shared/models/survey-results.model';
import { MySurveyAnswersResponse } from '../../../../shared/models/my-survey-answers.model';

export type InsightTone =
  | 'teal'
  | 'amber'
  | 'indigo'
  | 'rose'
  | 'slate'
  | 'violet';

export interface VisualInsight {
  id: string;
  tone: InsightTone;
  icon: string;
  title: string;
  detail: string;
  metricLabel: string | null;
  metricValue: string | null;
  percent: number | null;
}

export interface AnswerRankBar {
  label: string;
  count: number;
  percentage: number;
  isTop: boolean;
}

interface AnalyticsQuery {
  surveyId: string;
  ageGroup: string;
  gender: string;
  district: string;
}

@Component({
  selector: 'app-result',
  standalone: false,
  templateUrl: './result.component.html',
  styleUrl: './result.component.css',
  host: { ngSkipHydration: 'true' },
})
export class ResultComponent implements OnDestroy {
  private readonly analytics = inject(AnalyticsService);
  private readonly formDataService = inject(FormDataService);
  private readonly auth = inject(AuthService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly platformId = inject(PLATFORM_ID);
  private readonly browser = isPlatformBrowser(this.platformId);

  private surveysSub?: Subscription;
  private querySub?: Subscription;
  private myAnswersSub?: Subscription;
  private readonly query$ = new Subject<AnalyticsQuery>();

  readonly surveys = signal<SurveySummaryInfo[]>([]);
  readonly surveysLoading = signal(true);
  readonly surveysError = signal('');
  readonly latestSurveyId = signal('');
  readonly surveyId = signal('');
  readonly loading = signal(true);
  readonly errorMessage = signal('');
  readonly results = signal<SurveyResultsResponse | null>(null);
  readonly showDetails = signal<Record<string, boolean>>({});
  readonly selectedDim = signal<Record<string, DemographicDim>>({});
  /** questionId -> selected answerIds for the logged-in Cognito user. */
  readonly myAnswerIdsByQuestion = signal<Record<string, string[]>>({});

  readonly filterAgeGroup = signal('All');
  readonly filterGender = signal('All');
  readonly filterDistrict = signal('All');
  readonly surveyMenuOpen = signal(false);

  /** Stable options from unfiltered API payload (do not shrink when filters apply). */
  readonly filterOptions = signal<FilterOptions>({
    ageGroups: [],
    genders: [],
    districts: [],
  });

  readonly dimensions: { id: DemographicDim; label: string }[] = [
    { id: 'age', label: 'Age group' },
    { id: 'gender', label: 'Gender' },
    { id: 'district', label: 'District' },
  ];

  readonly hasRespondents = computed(
    () => (this.results()?.totalRespondents ?? 0) > 0,
  );

  readonly surveyTitle = computed(() => {
    const fromList = this.surveys().find((s) => s.id === this.surveyId());
    return (
      fromList?.surveyName ||
      this.results()?.surveySummary?.surveyName ||
      this.results()?.surveyName ||
      'Survey results'
    );
  });

  readonly surveyDescription = computed(
    () =>
      this.results()?.surveySummary?.description ||
      this.results()?.description ||
      '',
  );

  readonly responseRateNote = computed(
    () => this.results()?.surveySummary?.responseRateNote || '',
  );

  readonly keyInsights = computed(() => this.results()?.keyInsights || []);

  readonly visualKeyInsights = computed(() =>
    this.keyInsights().map((text, index) => this.toVisualInsight(text, `key-${index}`)),
  );

  readonly demographics = computed<DemographicOverview | null>(
    () =>
      this.results()?.overallDemographics ||
      this.results()?.demographicOverview ||
      null,
  );

  readonly overviewStats = computed(() => {
    const data = this.results();
    const respondents =
      data?.matchedRespondents ?? data?.totalRespondents ?? 0;
    const unfiltered = data?.unfilteredTotalRespondents ?? respondents;
    const questions = data?.totalQuestions ?? 0;
    const items = data?.questionResults || [];
    const answered = items.reduce(
      (sum, q) => sum + (q.answeredCount ?? q.totalResponses ?? 0),
      0,
    );
    const unanswered = items.reduce(
      (sum, q) => sum + (q.unansweredCount ?? 0),
      0,
    );
    const possible = respondents * questions;
    const completionRate =
      possible > 0 ? Math.round((answered / possible) * 1000) / 10 : null;

    return {
      respondents,
      unfiltered,
      questions,
      answered,
      unanswered,
      completionRate,
    };
  });

  readonly filtersActive = computed(
    () =>
      this.filterAgeGroup() !== 'All' ||
      this.filterGender() !== 'All' ||
      this.filterDistrict() !== 'All',
  );

  readonly ageGroupOptions = computed(() => [
    'All',
    ...this.uniqueOptions(this.filterOptions().ageGroups),
  ]);

  readonly genderOptions = computed(() => [
    'All',
    ...this.uniqueOptions(this.filterOptions().genders),
  ]);

  readonly districtOptions = computed(() => [
    'All',
    ...this.uniqueOptions(this.filterOptions().districts),
  ]);

  readonly activeFilterSummary = computed(() => {
    const parts: string[] = [];
    if (this.filterAgeGroup() !== 'All') {
      parts.push(`Age: ${this.filterAgeGroup()}`);
    }
    if (this.filterGender() !== 'All') {
      parts.push(`Gender: ${this.filterGender()}`);
    }
    if (this.filterDistrict() !== 'All') {
      parts.push(`District: ${this.filterDistrict()}`);
    }
    return parts.length ? parts.join(' · ') : 'All respondents';
  });

  /** Stable donut series — avoid new object identity every change-detection pass. */
  readonly ageChartSeries = computed(() =>
    this.segmentsToDonut(this.demographics()?.ageGroups || [], 'Age groups'),
  );

  readonly genderChartSeries = computed(() =>
    this.segmentsToDonut(this.demographics()?.genders || [], 'Gender'),
  );

  readonly districtChartSeries = computed(() =>
    this.segmentsToDonut(this.demographics()?.districts || [], 'Districts'),
  );

  readonly questionChartById = computed(() => {
    const map: Record<
      string,
      {
        chart: ChartSeries | null;
        labels: string[];
        percentages: number[];
      }
    > = {};
    for (const question of this.results()?.questionResults || []) {
      map[question.questionId] = {
        chart: this.buildPrimaryAnswerChart(question),
        labels: this.buildQuestionAnswerLabels(question),
        percentages: (question.answerDistribution || []).map(
          (row) => Number(row.percentage) || 0,
        ),
      };
    }
    return map;
  });

  constructor() {
    afterNextRender(() => {
      if (!this.browser) {
        return;
      }
      this.bindAnalyticsQueryStream();
      this.loadSurveyList();
    });
  }

  ngOnDestroy(): void {
    this.surveysSub?.unsubscribe();
    this.querySub?.unsubscribe();
    this.myAnswersSub?.unsubscribe();
    this.query$.complete();
  }

  isLatestSurvey(id: string): boolean {
    return !!id && id === this.latestSurveyId();
  }

  toggleSurveyMenu(): void {
    this.surveyMenuOpen.update((open) => !open);
  }

  closeSurveyMenu(): void {
    this.surveyMenuOpen.set(false);
  }

  chooseSurvey(surveyId: string): void {
    this.closeSurveyMenu();
    this.onSurveySelect(surveyId);
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: MouseEvent): void {
    if (!this.surveyMenuOpen()) {
      return;
    }
    const target = event.target as HTMLElement | null;
    if (target?.closest('.survey-picker')) {
      return;
    }
    this.closeSurveyMenu();
  }

  @HostListener('document:keydown.escape')
  onEscape(): void {
    this.closeSurveyMenu();
  }

  onSurveySelect(surveyId: string): void {
    const id = (surveyId || '').trim();
    if (!id || id === this.surveyId()) {
      return;
    }
    this.resetFilters();
    this.surveyId.set(id);
    this.myAnswerIdsByQuestion.set({});
    this.filterOptions.set({ ageGroups: [], genders: [], districts: [] });
    void this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { surveyId: id },
      queryParamsHandling: 'merge',
      replaceUrl: true,
    });
    this.enqueueLoad();
  }

  onFilterAgeChange(value: string): void {
    this.filterAgeGroup.set(value || 'All');
    this.enqueueLoad();
  }

  onFilterGenderChange(value: string): void {
    this.filterGender.set(value || 'All');
    this.enqueueLoad();
  }

  onFilterDistrictChange(value: string): void {
    this.filterDistrict.set(value || 'All');
    this.enqueueLoad();
  }

  resetFilters(): void {
    this.filterAgeGroup.set('All');
    this.filterGender.set('All');
    this.filterDistrict.set('All');
  }

  resetFiltersAndReload(): void {
    this.resetFilters();
    this.enqueueLoad();
  }

  retry(): void {
    if (this.surveysError()) {
      this.loadSurveyList();
      return;
    }
    this.enqueueLoad(true);
  }

  questionTitle(question: QuestionResult): string {
    return question.displayTitle || question.questionText || 'Untitled question';
  }

  answeredCount(question: QuestionResult): number {
    return question.answeredCount ?? question.totalResponses ?? 0;
  }

  isTextQuestion(question: QuestionResult): boolean {
    const category = (question.analysisCategory || '').toLowerCase();
    if (category === 'text') {
      return true;
    }
    const type = (question.questionType || '').toLowerCase();
    return ['text', 'textarea', 'open_text', 'open', 'short_text', 'long_text'].includes(
      type,
    );
  }

  isMultipleChoice(question: QuestionResult): boolean {
    return (question.analysisCategory || '').toLowerCase() === 'multiple_choice';
  }

  questionChart(question: QuestionResult): ChartSeries | null {
    return this.questionChartById()[question.questionId]?.chart || null;
  }

  questionAnswerLabels(question: QuestionResult): string[] {
    return this.questionChartById()[question.questionId]?.labels || [];
  }

  questionAnswerPercentages(question: QuestionResult): number[] {
    return this.questionChartById()[question.questionId]?.percentages || [];
  }

  /**
   * Indexes into the question's answerDistribution / vertical bar for "Your answer".
   * Prefers stable answerId matches; no marker when logged out or unanswered.
   */
  myAnswerIndexes(question: QuestionResult): number[] {
    if (!this.auth.isLoggedIn()) {
      return [];
    }
    const selected = this.myAnswerIdsByQuestion()[question.questionId] || [];
    if (!selected.length) {
      return [];
    }
    const selectedSet = new Set(selected.map((id) => String(id)));
    const dist = question.answerDistribution || [];
    const indexes: number[] = [];
    dist.forEach((row, index) => {
      const answerId = row.answerId != null ? String(row.answerId) : '';
      if (answerId && selectedSet.has(answerId)) {
        indexes.push(index);
      }
    });
    return indexes;
  }

  /**
   * Compact visual insight for a question — prefer most-popular finding over
   * long demographic comparison / count-only bullets.
   */
  keyInsight(
    question: QuestionResult,
  ): { text: string; percent: number | null } | null {
    if (this.isTextQuestion(question)) {
      const themes = question.textSummary?.recurringThemes || [];
      if (themes.length) {
        const top = themes[0] as { theme?: string; count?: number };
        const theme = top.theme || String(themes[0]);
        return {
          text: `Most common theme in text responses: “${theme}”.`,
          percent: null,
        };
      }
      const n = question.textSummary?.totalTextResponses ?? 0;
      return n > 0
        ? { text: `${n} text response(s) were submitted for this question.`, percent: null }
        : null;
    }

    const top = [...(question.answerDistribution || [])]
      .filter((row) => row.count > 0)
      .sort((a, b) => b.count - a.count || b.percentage - a.percentage)[0];

    if (top) {
      const label = this.answerLabel(top);
      const pct = Number(top.percentage);
      const pctText = Number.isFinite(pct) ? pct.toFixed(pct % 1 === 0 ? 0 : 1) : null;
      return {
        text: pctText
          ? `Most respondents selected “${label}” (${pctText}%).`
          : `Most respondents selected “${label}”.`,
        percent: Number.isFinite(pct) ? pct : null,
      };
    }

    // Fallback: first non-count insight from analytics (skip answered/unanswered tallies).
    const skip = /answered this question|left this question unanswered|unanswered/i;
    const fromApi = (question.insights || []).find((line) => !skip.test(line));
    return fromApi ? { text: fromApi, percent: null } : null;
  }

  /** Vertical column chart from analytics (forces chartType bar). */
  private buildPrimaryAnswerChart(question: QuestionResult): ChartSeries | null {
    if (this.isTextQuestion(question)) {
      return null;
    }
    // Prefer building from answerDistribution so counts stay aligned with tooltips.
    const fromDist = this.distributionToVerticalBar(question);
    if (fromDist) {
      return fromDist;
    }
    const charts = question.charts || {};
    const source =
      charts['answerDistributionBar'] ||
      charts['answerDistributionHorizontalBar'] ||
      charts['answerDistributionDonut'] ||
      null;
    if (!source) {
      return null;
    }
    return {
      chartType: 'bar',
      labels: [...(source.labels || [])],
      datasets: (source.datasets || []).map((ds) => ({
        ...ds,
        data: [...(ds.data || [])],
      })),
      valueUnit: source.valueUnit || 'count',
    };
  }

  private buildQuestionAnswerLabels(question: QuestionResult): string[] {
    const dist = question.answerDistribution || [];
    if (dist.length) {
      return dist.map((row) => this.answerLabel(row));
    }
    return (question.charts?.['answerDistributionBar']?.labels ||
      question.charts?.['answerDistributionHorizontalBar']?.labels ||
      []) as string[];
  }

  formatPercent(value: number | null | undefined): string {
    const n = Number(value);
    if (!Number.isFinite(n)) {
      return '0%';
    }
    return `${n.toFixed(n % 1 === 0 ? 0 : 1)}%`;
  }

  answerLabel(item: { answerText?: string; answer?: string }): string {
    return item.answer || item.answerText || '';
  }

  private segmentsToDonut(
    segments: DemographicSegment[],
    label: string,
  ): ChartSeries | null {
    const rows = (segments || []).filter((s) => s.count > 0);
    if (!rows.length) {
      return null;
    }
    return {
      chartType: 'donut',
      labels: rows.map((s) => s.label),
      datasets: [{ label, data: rows.map((s) => s.count) }],
      valueUnit: 'count',
    };
  }

  private distributionToVerticalBar(question: QuestionResult): ChartSeries | null {
    const rows = question.answerDistribution || [];
    if (!rows.length) {
      return null;
    }
    return {
      chartType: 'bar',
      labels: rows.map((r) => this.answerLabel(r)),
      datasets: [{ label: 'Responses', data: rows.map((r) => r.count) }],
      valueUnit: 'count',
    };
  }

  private bindAnalyticsQueryStream(): void {
    this.querySub = this.query$
      .pipe(
        debounceTime(150),
        distinctUntilChanged(
          (a, b) =>
            a.surveyId === b.surveyId &&
            a.ageGroup === b.ageGroup &&
            a.gender === b.gender &&
            a.district === b.district,
        ),
        tap(() => {
          this.loading.set(true);
          this.errorMessage.set('');
        }),
        switchMap((query) =>
          this.analytics
            .getSurveyResults(query.surveyId, {
              ageGroup: query.ageGroup,
              gender: query.gender,
              district: query.district,
            })
            .pipe(
              catchError((err: Error) => {
                this.errorMessage.set(
                  err?.message || 'Failed to load survey analytics.',
                );
                this.loading.set(false);
                return of(null);
              }),
            ),
        ),
      )
      .subscribe((data) => {
        if (!data) {
          return;
        }
        if (data.filterOptions) {
          this.filterOptions.set({
            ageGroups: this.uniqueOptions(data.filterOptions.ageGroups || []),
            genders: this.uniqueOptions(data.filterOptions.genders || []),
            districts: this.uniqueOptions(data.filterOptions.districts || []),
          });
          this.sanitizeActiveFilters();
        }

        const dims: Record<string, DemographicDim> = {};
        const details: Record<string, boolean> = { ...this.showDetails() };
        for (const q of data.questionResults || []) {
          dims[q.questionId] = this.selectedDim()[q.questionId] || 'age';
          if (details[q.questionId] === undefined) {
            details[q.questionId] = false;
          }
        }
        this.selectedDim.set(dims);
        this.showDetails.set(details);
        this.results.set(data);
        this.loading.set(false);
        this.loadMyAnswers(this.surveyId());
      });
  }

  private loadMyAnswers(surveyId: string): void {
    this.myAnswersSub?.unsubscribe();
    if (!surveyId || !this.auth.isLoggedIn()) {
      this.myAnswerIdsByQuestion.set({});
      return;
    }
    this.myAnswersSub = this.formDataService.getMySurveyAnswers(surveyId).subscribe({
      next: (payload: MySurveyAnswersResponse) => {
        const map: Record<string, string[]> = {};
        for (const row of payload?.answers || []) {
          if (!row?.questionId) {
            continue;
          }
          map[row.questionId] = (row.answerIds || [])
            .map((id) => String(id || '').trim())
            .filter(Boolean);
        }
        this.myAnswerIdsByQuestion.set(map);
      },
      error: () => {
        this.myAnswerIdsByQuestion.set({});
      },
    });
  }

  private enqueueLoad(force = false): void {
    const id = this.surveyId();
    if (!id || !this.browser) {
      return;
    }
    if (force) {
      this.analytics.invalidate(id);
    }
    this.query$.next({
      surveyId: id,
      ageGroup: this.filterAgeGroup(),
      gender: this.filterGender(),
      district: this.filterDistrict(),
    });
  }

  private loadSurveyList(): void {
    this.surveysLoading.set(true);
    this.surveysError.set('');
    this.surveysSub?.unsubscribe();
    this.surveysSub = this.formDataService.getSurveys().subscribe({
      next: (list) => {
        const surveys = list || [];
        this.surveys.set(surveys);
        this.surveysLoading.set(false);
        if (!surveys.length) {
          this.loading.set(false);
          this.errorMessage.set('No surveys are available yet.');
          return;
        }
        this.latestSurveyId.set(surveys[0].id);
        const fromQuery = (
          this.route.snapshot.queryParamMap.get('surveyId') || ''
        ).trim();
        const preferred =
          fromQuery && surveys.some((s) => s.id === fromQuery)
            ? fromQuery
            : surveys[0].id;
        this.surveyId.set(preferred);
        if (!fromQuery) {
          void this.router.navigate([], {
            relativeTo: this.route,
            queryParams: { surveyId: preferred },
            queryParamsHandling: 'merge',
            replaceUrl: true,
          });
        }
        this.enqueueLoad(true);
      },
      error: () => {
        this.surveysLoading.set(false);
        this.loading.set(false);
        const msg =
          'Unable to load surveys. Confirm the Spring Boot service is running.';
        this.surveysError.set(msg);
        this.errorMessage.set(msg);
      },
    });
  }

  private sanitizeActiveFilters(): void {
    const opts = this.filterOptions();
    if (
      this.filterAgeGroup() !== 'All' &&
      !opts.ageGroups.includes(this.filterAgeGroup())
    ) {
      this.filterAgeGroup.set('All');
    }
    if (
      this.filterGender() !== 'All' &&
      !opts.genders.includes(this.filterGender())
    ) {
      this.filterGender.set('All');
    }
    if (
      this.filterDistrict() !== 'All' &&
      !opts.districts.includes(this.filterDistrict())
    ) {
      this.filterDistrict.set('All');
    }
  }

  private uniqueOptions(values: string[]): string[] {
    const seen = new Set<string>();
    const out: string[] = [];
    for (const raw of values || []) {
      const v = String(raw || '').trim();
      if (!v || v.toLowerCase() === 'all' || seen.has(v)) {
        continue;
      }
      seen.add(v);
      out.push(v);
    }
    return out;
  }

  private toVisualInsight(text: string, id: string): VisualInsight {
    const tones: InsightTone[] = [
      'teal',
      'amber',
      'indigo',
      'rose',
      'slate',
      'violet',
    ];
    const icons = ['★', '%', '↗', '◆', '●', '▣'];
    const tone = tones[Math.abs(this.hash(id)) % tones.length];
    const icon = icons[Math.abs(this.hash(id + 'i')) % icons.length];

    const percentMatch = text.match(/(\d+(?:\.\d+)?)\s*%/);
    const percent = percentMatch ? Number(percentMatch[1]) : null;
    const quoted = text.match(/[“"]([^”"]+)[”"]/);
    const title = quoted?.[1] || this.insightTitle(text);
    const metricValue = percentMatch ? `${percentMatch[1]}%` : null;

    return {
      id,
      tone,
      icon,
      title,
      detail: text,
      metricLabel: percent != null ? 'of responses' : null,
      metricValue,
      percent,
    };
  }

  private insightTitle(text: string): string {
    const trimmed = text.trim();
    if (trimmed.length <= 42) {
      return trimmed;
    }
    return `${trimmed.slice(0, 39).trim()}…`;
  }

  private hash(value: string): number {
    let h = 0;
    for (let i = 0; i < value.length; i++) {
      h = (h << 5) - h + value.charCodeAt(i);
      h |= 0;
    }
    return h;
  }
}
