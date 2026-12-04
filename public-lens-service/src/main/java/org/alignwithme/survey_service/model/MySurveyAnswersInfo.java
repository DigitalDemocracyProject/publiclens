package org.alignwithme.survey_service.model;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.util.ArrayList;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class MySurveyAnswersInfo {

    private String surveyId;
    /** True when at least one response document matched the Cognito identity. */
    private boolean hasResponse;
    private List<MyQuestionAnswerInfo> answers = new ArrayList<>();
}
