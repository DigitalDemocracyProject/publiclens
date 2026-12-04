import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { ActivatedRoute, Router } from '@angular/router';
import { NO_ERRORS_SCHEMA } from '@angular/core';

import { ResultComponent } from './result.component';
import { AnalyticsService } from '../../../../analytics.service';
import { AuthService } from '../../../../auth.service';
import { FormDataService } from '../../../survey/services/form-data.service';

describe('ResultComponent', () => {
  let component: ResultComponent;
  let fixture: ComponentFixture<ResultComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ResultComponent],
      providers: [
        {
          provide: AnalyticsService,
          useValue: {
            getSurveyResults: () =>
              of({
                surveyId: 'test',
                surveyName: 'Test',
                description: '',
                totalRespondents: 0,
                totalQuestions: 0,
                demographicOverview: { ageGroups: [], districts: [], genders: [] },
                questionResults: [],
                warnings: ['No user responses found for this survey.'],
              }),
            invalidate: () => undefined,
          },
        },
        {
          provide: FormDataService,
          useValue: {
            getSurveys: () => of([]),
            getMySurveyAnswers: () =>
              of({ surveyId: 'test', hasResponse: false, answers: [] }),
          },
        },
        {
          provide: AuthService,
          useValue: {
            isLoggedIn: () => false,
            getBearerToken: () => null,
            getSub: () => null,
          },
        },
        {
          provide: Router,
          useValue: { navigate: () => Promise.resolve(true) },
        },
        {
          provide: ActivatedRoute,
          useValue: {
            snapshot: { queryParamMap: { get: () => null } },
            queryParamMap: of({
              get: () => null,
            }),
          },
        },
      ],
      schemas: [NO_ERRORS_SCHEMA],
    }).compileComponents();

    fixture = TestBed.createComponent(ResultComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('returns no my-answer indexes when logged out', () => {
    expect(
      component.myAnswerIndexes({
        questionId: 'q1',
        questionText: 'Q',
        questionType: 'radio',
        availableOptions: [],
        totalResponses: 1,
        unansweredCount: 0,
        answerDistribution: [
          { answerId: 'a1', answerText: 'Yes', count: 1, percentage: 100 },
        ],
        insights: [],
        demographicBreakdown: {
          ageGroups: [],
          districts: [],
          genders: [],
          charts: {},
        },
        charts: {},
      }),
    ).toEqual([]);
  });
});
