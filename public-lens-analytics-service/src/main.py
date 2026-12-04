from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router as survey_analysis_router

app = FastAPI(
    title="Survey Analyzer Service",
    description=(
        "PublicLens analytics microservice. Retrieves survey definitions and "
        "user responses from Spring Boot and produces question-level results, "
        "demographic breakdowns, and chart-ready aggregates."
    ),
    version="1.3.0",
)

# Explicit origins for the Angular portal (avoid wildcard in production).
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200",
    ],
    allow_credentials=True,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(
    survey_analysis_router,
    prefix="/api/v1/survey-analyzer",
    tags=["Survey Analysis"],
)


@app.get("/health")
def health_check():
    return {"status": "ok"}
