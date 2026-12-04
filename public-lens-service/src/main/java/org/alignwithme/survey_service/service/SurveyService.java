package org.alignwithme.survey_service.service;

import org.alignwithme.survey_service.entity.Demographic;
import org.alignwithme.survey_service.entity.Survey;
import org.alignwithme.survey_service.repository.DemographicRepository;
import org.alignwithme.survey_service.repository.SurveyRepository;
import org.alignwithme.survey_service.exception.ErrorMessage;
import org.alignwithme.survey_service.exception.ResourceNotFoundException;
import org.alignwithme.survey_service.model.SurveyInfo;
import org.alignwithme.survey_service.model.SurveySummaryInfo;
import org.alignwithme.survey_service.util.SurveyUtil;
import org.bson.types.ObjectId;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;
import java.util.stream.Collectors;

@Service
public class SurveyService {

    private final SurveyRepository surveyRepository;
    private final DemographicRepository demographicRepository;
    private final SurveyUtil surveyUtil;

    public SurveyService(SurveyRepository surveyRepository,
                         DemographicRepository demographicRepository,
                         SurveyUtil surveyUtil) {

        this.surveyRepository = surveyRepository;
        this.demographicRepository = demographicRepository;
        this.surveyUtil = surveyUtil;
    }

    /**
     * Returns all surveys sorted by creation time (newest first).
     * createdAt is derived from the MongoDB ObjectId timestamp.
     */
    public List<SurveySummaryInfo> getAllSurveys() {
        return surveyRepository.findAll().stream()
                .map(this::toSummary)
                .sorted(Comparator.comparing(
                        SurveySummaryInfo::getCreatedAt,
                        Comparator.nullsLast(Comparator.reverseOrder())))
                .collect(Collectors.toList());
    }

    public SurveyInfo getSurveyById(String id) {

        Optional<Survey> survey = surveyRepository.findById(id);

        Optional<Demographic> demographic = Optional.empty();
        if (survey.isPresent()) {
            String demographicId = survey.get().getDemographicId();
            if (demographicId != null && !demographicId.isBlank()) {
                demographic = demographicRepository.findById(demographicId);
            }
        }

        if (survey.isEmpty()) {
            throw new ResourceNotFoundException(ErrorMessage.SURVEY_NOT_FOUND.getMessage());
        } else if (demographic.isEmpty()) {
            throw new ResourceNotFoundException(ErrorMessage.DEMOGRAPHIC_NOT_FOUND.getMessage());
        }

        return surveyUtil.surveyToSurveyInfo(survey.get(), demographic.get());
    }

    private SurveySummaryInfo toSummary(Survey survey) {
        SurveySummaryInfo summary = new SurveySummaryInfo();
        summary.setId(survey.getId());
        summary.setSurveyName(
                survey.getSurveyName() != null && !survey.getSurveyName().isBlank()
                        ? survey.getSurveyName()
                        : "Untitled survey");
        summary.setDescription(survey.getDescription());
        summary.setCreatedAt(createdAtFromId(survey.getId()));
        return summary;
    }

    private Instant createdAtFromId(String id) {
        if (id == null || id.isBlank() || !ObjectId.isValid(id)) {
            return null;
        }
        return new ObjectId(id).getDate().toInstant();
    }
}
