import json
from typing import Any, Dict

from config import GEMINI_API_KEY, NICHE_CONFIG


def build_demo_package(topic: str) -> Dict[str, Any]:
    """Deterministic high-retention storyboard for offline/demo runs."""
    return {
        "topic": topic,
        "title": "How a $47 Billion Empire Collapsed in 6 Weeks",
        "alt_titles": [
            "The $47B Illusion: Inside the Fastest Corporate Meltdown",
            "Why Wall Street's Favorite Startup Imploded Overnight",
        ],
        "description": (
            "In 2019, one of the most hyped companies in Silicon Valley was valued at $47 billion. "
            "Six weeks after filing its S-1, the entire illusion shattered.\n\n"
            "In this breakdown, we trace the exact financial mechanics, lease-liability mismatch, "
            "and governance loopholes behind the collapse.\n\n"
            "Chapters:\n"
            "00:00 The $47 Billion Illusion\n"
            "00:08 The Business Model Trap\n"
            "00:16 The S-1 Filing Shock\n"
            "00:24 The Lesson Every Investor Learned\n\n"
            "#business #finance #casestudy #economics"
        ),
        "tags": [
            "business documentary",
            "corporate collapse",
            "finance explained",
            "startup failure",
            "wall street",
            "economics",
            "case study",
            "investing",
        ],
        "thumbnail_headline": "$47B GONE",
        "thumbnail_subtext": "IN 6 WEEKS",
        "scenes": [
            {
                "id": 1,
                "label": "THE HOOK",
                "narration": (
                    "Forty seven billion dollars. That was the price tag Wall Street put on a company "
                    "that lost two million dollars every single day."
                ),
                "callout": "$47B VALUATION -> -$2M / DAY",
                "visual_query": "wall street skyscrapers dark aerial night",
                "is_short_hook": True,
            },
            {
                "id": 2,
                "label": "THE TRAP",
                "narration": (
                    "On paper it looked like a hyper-growth tech unicorn. In reality, it signed "
                    "fifteen-year office leases and rented them out month to month."
                ),
                "callout": "15-YEAR DEBT vs 30-DAY REVENUE",
                "visual_query": "modern glass office building interior empty",
                "is_short_hook": True,
            },
            {
                "id": 3,
                "label": "THE COLLAPSE",
                "narration": (
                    "The moment the IPO paperwork went public, investors saw forty seven billion "
                    "in future lease obligations and pulled the plug in six weeks."
                ),
                "callout": "S-1 FILING EXPOSED EVERYTHING",
                "visual_query": "stock market crash red chart screen",
                "is_short_hook": False,
            },
            {
                "id": 4,
                "label": "THE TAKEAWAY",
                "narration": (
                    "Hype can inflate a valuation overnight, but cash flow always collects the bill. "
                    "Subscribe for weekly breakdowns of the hidden mechanics behind modern business."
                ),
                "callout": "CASH FLOW ALWAYS WINS",
                "visual_query": "financial analyst city skyline sunset",
                "is_short_hook": False,
            },
        ],
    }


def generate_script_package(topic: str, angle: str = "", demo: bool = False) -> Dict[str, Any]:
    """Generate full YouTube video package (metadata + storyboard scenes) via Gemini API."""
    if demo or not GEMINI_API_KEY:
        return build_demo_package(topic)

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = f"""You are a top 1% YouTube documentary scriptwriter targeting Tier-1 English audiences ({NICHE_CONFIG['target_audience']}).
Niche: {NICHE_CONFIG['name']} (High-RPM {NICHE_CONFIG['rpm_band']}).
Topic: {topic}
Angle: {angle or 'Deep analytical breakdown with sharp financial/economic insight.'}

Write an original, high-retention faceless YouTube script package as STRICT JSON with this exact schema:
{{
  "topic": "string",
  "title": "Punchy high-CTR title under 65 chars",
  "alt_titles": ["string", "string"],
  "description": "SEO-rich YouTube description with chapters and 4 hashtags",
  "tags": ["10 to 15 high-intent English keywords"],
  "thumbnail_headline": "2 to 3 BOLD words max",
  "thumbnail_subtext": "2 to 4 words max",
  "scenes": [
    {{
      "id": 1,
      "label": "SHORT SECTION TAG (2-3 words)",
      "narration": "Spoken English narration for this scene (35-65 words, punchy documentary pacing, zero fluff)",
      "callout": "Short on-screen stat or thesis (max 6 words)",
      "visual_query": "3-5 English keywords for Pexels stock video search",
      "is_short_hook": true
    }}
  ]
}}

Requirements:
- Create 10 to 14 scenes totaling roughly 600-900 spoken words (~4 to 6 minutes of dense, zero-fluff pacing).
- Scene 1 MUST be an immediate 0-10 second pattern-interrupt hook (no 'Welcome back to my channel').
- Mark the strongest 2-3 consecutive scenes (usually scenes 1-2) with "is_short_hook": true for auto-Shorts clipping.
- Every fact must be accurate, analytical, and original commentary (safe for YouTube monetization).
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )
    data = json.loads(response.text)
    if not data.get("scenes"):
        raise ValueError("Gemini returned empty scenes list.")
    return data
