package org.alignwithme.survey_service.service;

import org.alignwithme.survey_service.entity.Answer;
import org.alignwithme.survey_service.entity.Question;
import org.alignwithme.survey_service.entity.UserResponse;
import org.alignwithme.survey_service.model.MySurveyAnswersInfo;
import org.alignwithme.survey_service.repository.UserResponseRepository;
import org.alignwithme.survey_service.security.CognitoAuthenticatedUser;
import org.alignwithme.survey_service.util.UserResponseUtil;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentMatchers;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class UserResponseServiceMyAnswersTest {

    @Mock
    private UserResponseRepository repository;

    @Mock
    private UserResponseUtil util;

    private UserResponseService service;

    @BeforeEach
    void setUp() {
        service = new UserResponseService(repository, util);
    }

    @Test
    void returnsEmptyWhenNoMatchingResponse() {
        CognitoAuthenticatedUser user = new CognitoAuthenticatedUser(
                "sub-1",
                CognitoAuthenticatedUser.buildKeys("sub-1", "a@example.com", null)
        );
        when(repository.findBySurveyIdAndUserIdIn(
                eq("survey-1"),
                ArgumentMatchers.argThat(keys ->
                        keys != null
                                && keys.contains("sub-1")
                                && keys.contains("a@example.com")
                )
        )).thenReturn(List.of());

        MySurveyAnswersInfo result = service.getMyAnswersForSurvey("survey-1", user);

        assertFalse(result.isHasResponse());
        assertTrue(result.getAnswers().isEmpty());
    }

    @Test
    void picksLatestDocumentAndExposesAnswerIds() {
        CognitoAuthenticatedUser user = new CognitoAuthenticatedUser(
                "sub-1",
                CognitoAuthenticatedUser.buildKeys("sub-1", "a@example.com", null)
        );

        UserResponse older = new UserResponse();
        older.setId("aaaaaaaaaaaaaaaaaaaaaaaa");
        older.setSurveyId("survey-1");
        older.setUserId("a@example.com");
        older.setUserAnswers(List.of(
                new Question("q1", "Q1", "radio", List.of(new Answer("ans-old", "Old")))
        ));

        UserResponse newer = new UserResponse();
        newer.setId("bbbbbbbbbbbbbbbbbbbbbbbb");
        newer.setSurveyId("survey-1");
        newer.setUserId("sub-1");
        newer.setUserAnswers(List.of(
                new Question("q1", "Q1", "radio", List.of(new Answer("ans-new", "New"))),
                new Question("q2", "Q2", "checkbox", List.of(
                        new Answer("ans-a", "A"),
                        new Answer("ans-b", "B")
                ))
        ));

        when(repository.findBySurveyIdAndUserIdIn(
                eq("survey-1"),
                ArgumentMatchers.argThat(keys ->
                        keys != null
                                && keys.contains("sub-1")
                                && keys.contains("a@example.com")
                )
        )).thenReturn(List.of(older, newer));

        MySurveyAnswersInfo result = service.getMyAnswersForSurvey("survey-1", user);

        assertTrue(result.isHasResponse());
        assertEquals(2, result.getAnswers().size());
        assertEquals("q1", result.getAnswers().get(0).getQuestionId());
        assertEquals(List.of("ans-new"), result.getAnswers().get(0).getAnswerIds());
        assertEquals("q2", result.getAnswers().get(1).getQuestionId());
        assertEquals(List.of("ans-a", "ans-b"), result.getAnswers().get(1).getAnswerIds());
    }
}
