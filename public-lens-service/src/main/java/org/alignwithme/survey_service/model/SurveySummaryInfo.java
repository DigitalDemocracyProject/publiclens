package org.alignwithme.survey_service.model;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.Instant;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class SurveySummaryInfo {

    private String id;
    private String surveyName;
    private String description;
    /** Derived from MongoDB ObjectId timestamp when no explicit createdAt exists. */
    private Instant createdAt;
}
