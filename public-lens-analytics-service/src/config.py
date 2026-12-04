from dotenv import load_dotenv
import os

load_dotenv()

SPRING_BOOT_API_URL = os.getenv("SPRING_BOOT_API_URL", "http://localhost:8080").rstrip("/")
HTTP_TIMEOUT_SECONDS = float(os.getenv("HTTP_TIMEOUT_SECONDS", "15"))
API_KEY = os.getenv("API_KEY")

# Demographic questionIds used by PublicLens seed / form data
AGE_QUESTION_IDS = {"d1"}
GENDER_QUESTION_IDS = {"d2"}
DISTRICT_QUESTION_IDS = {"d3"}

# Canonical age-group labels for analytics (map from actual answer text)
AGE_GROUP_BUCKETS = [
    "Under 18",
    "18–24",
    "25–34",
    "35–44",
    "45–54",
    "55–64",
    "65 and above",
    "Unknown",
]
