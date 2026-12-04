package org.alignwithme.survey_service.controller;

import org.alignwithme.survey_service.service.SurveyService;
import org.alignwithme.survey_service.model.SurveyInfo;
import org.alignwithme.survey_service.model.SurveySummaryInfo;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("api/v1/survey")
public class SurveyController {

    private final SurveyService surveyService;

    public SurveyController(SurveyService surveyService) {
        this.surveyService = surveyService;
    }

    /** List all surveys, newest first (createdAt from Mongo ObjectId). */
    @GetMapping
    public ResponseEntity<List<SurveySummaryInfo>> getAllSurveys() {
        return ResponseEntity.ok(surveyService.getAllSurveys());
    }

    @GetMapping("{id}")
    public ResponseEntity<SurveyInfo> getSurveyById(@PathVariable String id) {
        return ResponseEntity.ok(surveyService.getSurveyById(id));
    }
}
