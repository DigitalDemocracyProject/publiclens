package org.alignwithme.survey_service.service;

import org.alignwithme.survey_service.entity.Answer;
import org.alignwithme.survey_service.entity.Question;
import org.alignwithme.survey_service.entity.UserResponse;
import org.alignwithme.survey_service.model.MyQuestionAnswerInfo;
import org.alignwithme.survey_service.model.MySurveyAnswersInfo;
import org.alignwithme.survey_service.model.UserResponseInfo;
import org.alignwithme.survey_service.repository.UserResponseRepository;
import org.alignwithme.survey_service.security.CognitoAuthenticatedUser;
import org.alignwithme.survey_service.util.UserResponseUtil;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
public class UserResponseService {

    private final UserResponseRepository userResponseRepository;
    private final UserResponseUtil userResponseUtil;

    public UserResponseService(UserResponseRepository userResponseRepository,
                               UserResponseUtil userResponseUtil) {
        this.userResponseRepository = userResponseRepository;
        this.userResponseUtil = userResponseUtil;
    }

    public UserResponse submitUserResponse(UserResponseInfo userResponseInfo) {

        UserResponse userResponse = userResponseUtil.userResponseInfoToUserResponse(userResponseInfo);
        return userResponseRepository.save(userResponse);
    }

    public List<UserResponseInfo> getUserResponsesBySurveyId(String surveyId) {

        List<UserResponse> userResponses = userResponseRepository.findBySurveyId(surveyId);
        return userResponses.stream()
                .map(userResponseUtil::userResponseToUserResponseInfo).collect(Collectors.toList());
    }

    /**
     * Returns the authenticated user's selected answer option IDs for one survey.
     * <p>
     * Existing submission behaviour always inserts a new document (no upsert).
     * When multiple documents match Cognito identity keys, the latest Mongo id wins.
     * Historical responses may store email as userId; Cognito {@code sub} is preferred going forward.
     */
    public MySurveyAnswersInfo getMyAnswersForSurvey(String surveyId, CognitoAuthenticatedUser user) {
        MySurveyAnswersInfo result = new MySurveyAnswersInfo();
        result.setSurveyId(surveyId);
        result.setHasResponse(false);
        result.setAnswers(new ArrayList<>());

        if (surveyId == null || surveyId.isBlank() || user == null || user.getIdentityKeys().isEmpty()) {
            return result;
        }

        List<String> keys = new ArrayList<>(user.getIdentityKeys());
        List<UserResponse> matches =
                userResponseRepository.findBySurveyIdAndUserIdIn(surveyId, keys);
        if (matches == null || matches.isEmpty()) {
            return result;
        }

        UserResponse latest = matches.stream()
                .filter(r -> r.getId() != null)
                .max(Comparator.comparing(UserResponse::getId))
                .orElse(matches.get(matches.size() - 1));

        Map<String, MyQuestionAnswerInfo> byQuestion = new LinkedHashMap<>();
        appendAnswers(byQuestion, latest.getUserAnswers());
        // Demographics are not charted as question bars on Results, so omit them.

        result.setHasResponse(true);
        result.setAnswers(new ArrayList<>(byQuestion.values()));
        return result;
    }

    private void appendAnswers(Map<String, MyQuestionAnswerInfo> byQuestion, List<Question> questions) {
        if (questions == null) {
            return;
        }
        for (Question question : questions) {
            if (question == null || question.getQuestionId() == null || question.getQuestionId().isBlank()) {
                continue;
            }
            MyQuestionAnswerInfo row = byQuestion.computeIfAbsent(
                    question.getQuestionId(),
                    id -> new MyQuestionAnswerInfo(id, new ArrayList<>())
            );
            if (question.getAnswers() == null) {
                continue;
            }
            for (Answer answer : question.getAnswers()) {
                if (answer == null || answer.getAnswerId() == null || answer.getAnswerId().isBlank()) {
                    continue;
                }
                String answerId = answer.getAnswerId().trim();
                if (!row.getAnswerIds().contains(answerId)) {
                    row.getAnswerIds().add(answerId);
                }
            }
        }
    }
}
