/** Spring Boot GET /api/v1/user-response/me/{surveyId} */

export interface MyQuestionAnswer {
  questionId: string;
  answerIds: string[];
}

export interface MySurveyAnswersResponse {
  surveyId: string;
  hasResponse: boolean;
  answers: MyQuestionAnswer[];
}
