from pathlib import Path
from typing import Any, Dict, Optional

import requests

from config import MUSE_API_KEY, MUSE_COLLECTION_ID

MUSE_UPLOAD_URL = "https://muse.ai/api/files/upload"
MUSE_VIDEOS_URL = "https://muse.ai/api/files/videos"


def is_muse_configured() -> bool:
    return bool(MUSE_API_KEY)


def upload_to_muse(
    video_path: Path,
    title: str,
    description: str = "",
    collection_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Upload rendered video to muse.ai for AI indexing, auto-transcription,
    cloud hosting, and downstream automation (e.g. Make.com / webhooks).
    """
    if not MUSE_API_KEY:
        return {
            "uploaded": False,
            "skipped": True,
            "reason": "MUSE_API_KEY not set in .env",
        }

    headers = {"Key": MUSE_API_KEY}
    with open(video_path, "rb") as fh:
        files = {"file": (video_path.name, fh, "video/mp4")}
        r = requests.post(MUSE_UPLOAD_URL, headers=headers, files=files, timeout=300)
        r.raise_for_status()
        upload_data = r.json()

    fid = upload_data.get("fid")
    svid = upload_data.get("svid")

    # Attach metadata (title/description/collection) if svid returned
    if svid:
        meta_payload: Dict[str, Any] = {"title": title}
        if description:
            meta_payload["description"] = description[:2000]
        cid = collection_id or MUSE_COLLECTION_ID
        if cid:
            meta_payload["collection"] = cid
        try:
            requests.post(
                f"{MUSE_VIDEOS_URL}/{svid}",
                headers=headers,
                json=meta_payload,
                timeout=30,
            )
        except Exception:
            pass

    return {
        "uploaded": True,
        "fid": fid,
        "svid": svid,
        "embed_url": f"https://muse.ai/v/{svid}" if svid else "",
        "raw": upload_data,
    }
