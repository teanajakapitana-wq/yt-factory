import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

OUTPUT_DIR = BASE_DIR / "output"
ASSETS_DIR = BASE_DIR / "assets"
LOGS_DIR = BASE_DIR / "logs"

for _d in (OUTPUT_DIR, ASSETS_DIR, LOGS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Niche Preset: High-RPM ($10-$20) Tier-1 English (US/UK/CA/AU)
NICHE_CONFIG = {
    "name": "Dark Business & Corporate Breakdowns",
    "language": "English (US)",
    "target_audience": "US, UK, Canada, Australia — finance, business & tech-curious viewers",
    "rpm_band": "$10-$20",
    "search_queries": [
        "why company collapsed business documentary",
        "biggest corporate scam explained",
        "how billion dollar company failed",
        "hidden economics business breakdown",
    ],
    "youtube_category_id": "27",  # Education
}

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "").strip()
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "").strip()
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()
MUSE_API_KEY = os.getenv("MUSE_API_KEY", "").strip()
MUSE_COLLECTION_ID = os.getenv("MUSE_COLLECTION_ID", "").strip()

YOUTUBE_CLIENT_SECRETS = BASE_DIR / os.getenv("YOUTUBE_CLIENT_SECRETS", "client_secrets.json")
YOUTUBE_TOKEN_FILE = BASE_DIR / os.getenv("YOUTUBE_TOKEN_FILE", "youtube_token.json")
PUBLISH_UTC_HOUR = int(os.getenv("PUBLISH_UTC_HOUR", "21"))
DEFAULT_VOICE_EDGE = os.getenv("DEFAULT_VOICE_EDGE", "en-US-AndrewMultilingualNeural")
