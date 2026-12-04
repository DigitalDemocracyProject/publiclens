from services.demographic_service import (
    build_demographic_overview,
    map_age_to_bucket,
    normalize_district_name,
)
from tests.fixtures import TEST_RESPONSES


def test_map_age_to_bucket_from_publiclens_labels():
    assert map_age_to_bucket("18 – 24 years") == "18–24"
    assert map_age_to_bucket("25 – 34 years") == "25–34"
    assert map_age_to_bucket("65 years and older") == "65 and above"
    assert map_age_to_bucket(None) == "Unknown"
    assert map_age_to_bucket("") == "Unknown"


def test_normalize_district_name():
    assert normalize_district_name("kalutara") == "Kalutara"
    assert normalize_district_name("  Colombo  ") == "Colombo"
    assert normalize_district_name(None) == "Unknown"


def test_demographic_overview_counts_and_missing():
    overview, rows = build_demographic_overview(TEST_RESPONSES)
    assert len(rows) == 5

    age_labels = {segment.label: segment.count for segment in overview.ageGroups}
    assert age_labels["18–24"] == 2
    assert age_labels["35–44"] == 2
    assert age_labels["Unknown"] == 1

    gender_labels = {segment.label: segment.count for segment in overview.genders}
    assert gender_labels["Female"] == 2
    assert gender_labels["Male"] == 2
    assert gender_labels["Unknown"] == 1

    district_labels = {segment.label: segment.count for segment in overview.districts}
    assert district_labels["Colombo"] == 2
    assert district_labels["Gampaha"] == 1
    assert district_labels["Kalutara"] == 1
    assert district_labels["Unknown"] == 1

    total = sum(segment.count for segment in overview.ageGroups)
    assert total == 5
    assert abs(sum(segment.percentage for segment in overview.ageGroups) - 100.0) < 0.1
    assert overview.charts["ageGroupsDonut"].chartType == "donut"
    assert overview.charts["districtsHorizontalBar"].chartType == "horizontal_bar"
