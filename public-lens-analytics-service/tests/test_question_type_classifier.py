from services.question_type_classifier import classify_question, compute_average_score, likert_or_rating_scores


def test_classify_likert_from_radio_options():
    result = classify_question(
        {
            "type": "radio",
            "answers": [
                {"text": "Strongly agree"},
                {"text": "Agree"},
                {"text": "Neutral"},
                {"text": "Oppose"},
                {"text": "Strongly oppose"},
            ],
        }
    )
    assert result["analysisCategory"] == "likert"
    assert result["displayType"] == "Likert scale"


def test_classify_checkbox_multiple_choice():
    result = classify_question({"type": "checkbox", "answers": [{"text": "A"}, {"text": "B"}]})
    assert result["analysisCategory"] == "multiple_choice"
    assert result["isMultiSelect"] is True


def test_classify_yes_no():
    result = classify_question(
        {"type": "radio", "answers": [{"text": "Yes"}, {"text": "No"}]}
    )
    assert result["analysisCategory"] == "yes_no"


def test_classify_rating():
    result = classify_question(
        {
            "type": "radio",
            "answers": [{"text": "1"}, {"text": "2"}, {"text": "3"}, {"text": "4"}, {"text": "5"}],
        }
    )
    assert result["analysisCategory"] == "rating"
    scores = likert_or_rating_scores(["1", "2", "3", "4", "5"], "rating")
    avg = compute_average_score({"1": 1, "5": 1}, scores)
    assert avg is not None
    assert avg[0] == 3.0


def test_classify_text():
    result = classify_question({"type": "text", "answers": []})
    assert result["analysisCategory"] == "text"
    assert result["displayType"] == "Text response"
