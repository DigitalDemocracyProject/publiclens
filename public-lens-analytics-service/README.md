# PublicLens Analytics Service

FastAPI microservice that analyses PublicLens survey responses. It talks only to the Spring Boot backend (never MongoDB directly).

## Setup

```bash
cd public-lens-analytics-service
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Run

```bash
cd src
uvicorn main:app --reload --port 8000
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/api/v1/survey-analyzer/{surveyId}/results` | Chart-ready survey results dashboard payload |
| GET | `/api/v1/survey-analyzer/analyze?surveyId=` | Legacy crosstab payload |

### Results payload sections

- `surveySummary` / top-level survey fields — summary cards
- `overallDemographics` (= `demographicOverview`) — donut/bar charts for age, gender, district
- `questionResults[]` — per-question distributions, scores, demographic comparisons, chart series
- `keyInsights` — survey-level factual insights
- Use `displayTitle` / `answer` / `displayType` for UI labels (not `questionId` / raw `questionType`)

## Spring Boot dependencies

- `GET {SPRING_BOOT_API_URL}/api/v1/survey/{id}`
- `GET {SPRING_BOOT_API_URL}/api/v1/user-response/get-by-survey-id/{surveyId}`

## Tests

```bash
cd public-lens-analytics-service
PYTHONPATH=src pytest -q
```
