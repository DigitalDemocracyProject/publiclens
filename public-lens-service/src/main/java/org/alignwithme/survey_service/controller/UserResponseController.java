package org.alignwithme.survey_service.controller;

import org.alignwithme.survey_service.entity.UserResponse;
import org.alignwithme.survey_service.model.MySurveyAnswersInfo;
import org.alignwithme.survey_service.model.UserResponseInfo;
import org.alignwithme.survey_service.security.CognitoAuthenticatedUser;
import org.alignwithme.survey_service.security.CognitoJwtValidator;
import org.alignwithme.survey_service.service.UserResponseService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("api/v1/user-response")
public class UserResponseController {

    private final UserResponseService userResponseService;
    private final CognitoJwtValidator cognitoJwtValidator;

    public UserResponseController(UserResponseService userResponseService,
                                  CognitoJwtValidator cognitoJwtValidator) {
        this.userResponseService = userResponseService;
        this.cognitoJwtValidator = cognitoJwtValidator;
    }

    @PostMapping
    public ResponseEntity<UserResponse> submitUserResponse(@RequestBody UserResponseInfo userResponseInfo) {
        return ResponseEntity.ok(userResponseService.submitUserResponse(userResponseInfo));
    }

    @GetMapping("get-by-survey-id/{surveyId}")
    public ResponseEntity<List<UserResponseInfo>> getUserResponsesBySurveyId(@PathVariable String surveyId) {
        return ResponseEntity.ok(userResponseService.getUserResponsesBySurveyId(surveyId));
    }

    /**
     * Authenticated user's own selected answers for a survey (questionId + answerIds only).
     * Identity comes from the Cognito JWT — never from a client-supplied userId query/body.
     */
    @GetMapping("me/{surveyId}")
    public ResponseEntity<MySurveyAnswersInfo> getMyAnswersForSurvey(
            @PathVariable String surveyId,
            @RequestHeader(value = "Authorization", required = false) String authorization
    ) {
        CognitoAuthenticatedUser user = cognitoJwtValidator.validateBearerToken(authorization);
        return ResponseEntity.ok(userResponseService.getMyAnswersForSurvey(surveyId, user));
    }
}
