"""Clearly labelled TEST DATA fixtures mirroring PublicLens JSON shapes."""

TEST_SURVEY_ID = "test-survey-001"

TEST_SURVEY = {
    "id": TEST_SURVEY_ID,
    "surveyName": "TEST DATA: Opinion Survey",
    "description": "TEST DATA survey used only in unit tests",
    "demographics": [
        {
            "questionId": "d1",
            "text": "Age group?",
            "type": "radio",
            "answers": [
                {"answerId": "d1_a1", "text": "18 – 24 years"},
                {"answerId": "d1_a2", "text": "25 – 34 years"},
                {"answerId": "d1_a3", "text": "35 – 44 years"},
            ],
        },
        {
            "questionId": "d2",
            "text": "Gender?",
            "type": "radio",
            "answers": [
                {"answerId": "d2_a1", "text": "Male"},
                {"answerId": "d2_a2", "text": "Female"},
                {"answerId": "d2_a3", "text": "Other"},
            ],
        },
        {
            "questionId": "d3",
            "text": "District?",
            "type": "radio",
            "answers": [
                {"answerId": "d3_a1", "text": "Colombo"},
                {"answerId": "d3_a2", "text": "Gampaha"},
                {"answerId": "d3_a3", "text": "Kalutara"},
            ],
        },
    ],
    "questions": [
        {
            "questionId": "q1",
            "text": "TEST DATA: Do you support policy X?",
            "type": "radio",
            "answers": [
                {"answerId": "q1_a1", "text": "Strongly agree"},
                {"answerId": "q1_a2", "text": "Agree"},
                {"answerId": "q1_a3", "text": "Neutral"},
                {"answerId": "q1_a4", "text": "Oppose"},
                {"answerId": "q1_a5", "text": "Strongly oppose"},
            ],
        },
        {
            "questionId": "q2",
            "text": "TEST DATA: Which topics matter? (multi)",
            "type": "checkbox",
            "answers": [
                {"answerId": "q2_a1", "text": "Economy"},
                {"answerId": "q2_a2", "text": "Education"},
                {"answerId": "q2_a3", "text": "Health"},
            ],
        },
        {
            "questionId": "q3",
            "text": "TEST DATA: Any additional comments?",
            "type": "text",
            "answers": [],
        },
    ],
}


def _demo(age_text, gender_text, district_text, age_id="d1_a1", gender_id="d2_a1", district_id="d3_a1"):
    return [
        {
            "questionId": "d1",
            "text": "Age group?",
            "type": "radio",
            "answers": [{"answerId": age_id, "text": age_text}],
        },
        {
            "questionId": "d2",
            "text": "Gender?",
            "type": "radio",
            "answers": [{"answerId": gender_id, "text": gender_text}],
        },
        {
            "questionId": "d3",
            "text": "District?",
            "type": "radio",
            "answers": [{"answerId": district_id, "text": district_text}],
        },
    ]


TEST_RESPONSES = [
    {
        "surveyId": TEST_SURVEY_ID,
        "demographics": _demo("18 – 24 years", "Female", "Colombo", "d1_a1", "d2_a2", "d3_a1"),
        "userAnswers": [
            {
                "questionId": "q1",
                "text": "TEST DATA: Do you support policy X?",
                "type": "radio",
                "answers": [{"answerId": "q1_a1", "text": "Strongly agree"}],
            },
            {
                "questionId": "q2",
                "text": "TEST DATA: Which topics matter? (multi)",
                "type": "checkbox",
                "answers": [
                    {"answerId": "q2_a1", "text": "Economy"},
                    {"answerId": "q2_a2", "text": "Education"},
                ],
            },
            {
                "questionId": "q3",
                "text": "TEST DATA: Any additional comments?",
                "type": "text",
                "answers": [{"answerId": None, "text": "Need better schools"}],
            },
        ],
    },
    {
        "surveyId": TEST_SURVEY_ID,
        "demographics": _demo("18 – 24 years", "Male", "Colombo", "d1_a1", "d2_a1", "d3_a1"),
        "userAnswers": [
            {
                "questionId": "q1",
                "text": "TEST DATA: Do you support policy X?",
                "type": "radio",
                "answers": [{"answerId": "q1_a1", "text": "Strongly agree"}],
            },
            {
                "questionId": "q2",
                "text": "TEST DATA: Which topics matter? (multi)",
                "type": "checkbox",
                "answers": [{"answerId": "q2_a1", "text": "Economy"}],
            },
            {
                "questionId": "q3",
                "text": "TEST DATA: Any additional comments?",
                "type": "text",
                "answers": [{"answerId": None, "text": "Need better schools"}],
            },
        ],
    },
    {
        "surveyId": TEST_SURVEY_ID,
        "demographics": _demo("35 – 44 years", "Male", "Gampaha", "d1_a3", "d2_a1", "d3_a2"),
        "userAnswers": [
            {
                "questionId": "q1",
                "text": "TEST DATA: Do you support policy X?",
                "type": "radio",
                "answers": [{"answerId": "q1_a4", "text": "Oppose"}],
            },
            {
                "questionId": "q2",
                "text": "TEST DATA: Which topics matter? (multi)",
                "type": "checkbox",
                "answers": [{"answerId": "q2_a3", "text": "Health"}],
            },
            # q3 unanswered
        ],
    },
    {
        "surveyId": TEST_SURVEY_ID,
        "demographics": _demo("35 – 44 years", "Female", "kalutara", "d1_a3", "d2_a2", "d3_a3"),
        "userAnswers": [
            {
                "questionId": "q1",
                "text": "TEST DATA: Do you support policy X?",
                "type": "radio",
                "answers": [{"answerId": "q1_a2", "text": "Agree"}],
            },
            {
                "questionId": "q2",
                "text": "TEST DATA: Which topics matter? (multi)",
                "type": "checkbox",
                "answers": [
                    {"answerId": "q2_a2", "text": "Education"},
                    {"answerId": "q2_a3", "text": "Health"},
                ],
            },
            {
                "questionId": "q3",
                "text": "TEST DATA: Any additional comments?",
                "type": "text",
                "answers": [{"answerId": None, "text": "Focus on healthcare"}],
            },
        ],
    },
    {
        # Missing demographics entirely
        "surveyId": TEST_SURVEY_ID,
        "demographics": [],
        "userAnswers": [
            {
                "questionId": "q1",
                "text": "TEST DATA: Do you support policy X?",
                "type": "radio",
                "answers": [{"answerId": "q1_a3", "text": "Neutral"}],
            }
        ],
    },
]
