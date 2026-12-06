from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import (
    NICHE_CONFIG,
    PUBLISH_UTC_HOUR,
    YOUTUBE_CLIENT_SECRETS,
    YOUTUBE_TOKEN_FILE,
)

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]


def is_youtube_configured() -> bool:
    return YOUTUBE_CLIENT_SECRETS.exists()


def next_us_prime_time_iso(days_ahead: int = 1) -> str:
    """Return ISO-8601 UTC timestamp for next US Prime Time slot (default 21:00 UTC = 16:00 EST)."""
    now = datetime.now(timezone.utc)
    target = (now + timedelta(days=days_ahead)).replace(
        hour=PUBLISH_UTC_HOUR, minute=0, second=0, microsecond=0
    )
    return target.strftime("%Y-%m-%dT%H:%M:%SZ")


def _get_youtube_service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if YOUTUBE_TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(YOUTUBE_TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not YOUTUBE_CLIENT_SECRETS.exists():
                raise FileNotFoundError(
                    f"Missing {YOUTUBE_CLIENT_SECRETS}. Download OAuth2 Desktop credentials from Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(YOUTUBE_CLIENT_SECRETS), SCOPES)
            creds = flow.run_local_server(port=0)
        YOUTUBE_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def build_upload_body(
    title: str,
    description: str,
    tags: List[str],
    publish_at_iso: Optional[str] = None,
    category_id: str = NICHE_CONFIG["youtube_category_id"],
) -> Dict[str, Any]:
    status: Dict[str, Any] = {
        "privacyStatus": "private",
        "selfDeclaredMadeForKids": False,
    }
    if publish_at_iso:
        status["publishAt"] = publish_at_iso
    return {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags[:20],
            "categoryId": category_id,
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en-US",
        },
        "status": status,
    }


def upload_to_youtube(
    video_path: Path,
    title: str,
    description: str,
    tags: List[str],
    thumbnail_path: Optional[Path] = None,
    schedule_days_ahead: int = 1,
) -> Dict[str, Any]:
    """Upload MP4 to YouTube via Data API v3, set thumbnail, and schedule for US Prime Time."""
    if not is_youtube_configured():
        return {
            "uploaded": False,
            "skipped": True,
            "reason": f"{YOUTUBE_CLIENT_SECRETS.name} not found — run OAuth setup to enable auto-publish",
        }

    from googleapiclient.http import MediaFileUpload

    yt = _get_youtube_service()
    publish_at = next_us_prime_time_iso(days_ahead=schedule_days_ahead)
    body = build_upload_body(title, description, tags, publish_at_iso=publish_at)

    media = MediaFileUpload(str(video_path), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        _, response = request.next_chunk()

    video_id = response["id"]

    if thumbnail_path and thumbnail_path.exists():
        yt.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(str(thumbnail_path), mimetype="image/png"),
        ).execute()

    return {
        "uploaded": True,
        "video_id": video_id,
        "url": f"https://youtube.com/watch?v={video_id}",
        "scheduled_publish_at": publish_at,
    }
