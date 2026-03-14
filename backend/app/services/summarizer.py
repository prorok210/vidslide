"""Summarization and slide content generation using GPT-4o."""

from __future__ import annotations

import json
import logging

from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.models import Slide, SlideContent

logger = logging.getLogger(__name__)

SUMMARY_SYSTEM_PROMPT = """You are a professional content summarizer.
Given a video transcript, produce a clear, concise summary in 3-5 paragraphs.
Focus on key ideas, insights, and conclusions. Write in the language of the transcript."""

SLIDES_SYSTEM_PROMPT = """You are a presentation designer.
Given a video transcript and its summary, create slide content for a presentation.

Return ONLY valid JSON with this exact structure:
{
  "title": "Presentation Title",
  "slides": [
    {"title": "Slide Title", "bullet_points": ["Point 1", "Point 2", "Point 3"]}
  ]
}

Rules:
- Create 5-15 slides depending on content length
- Each slide: 3-6 bullet points
- Bullet points: 1-2 sentences max, concise
- First slide should be an overview/introduction
- Last slide should be key takeaways
- Write in the language of the transcript"""


class SlideContentGenerationError(Exception):
    pass


def _get_client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    reraise=True,
)
def generate_summary(transcript: str) -> str:
    """Generate a 3-5 paragraph summary from transcript text."""
    logger.info(f"Starting summary generation: transcript_length={len(transcript)} chars")
    
    client = _get_client()
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
            {"role": "user", "content": f"Summarize this video transcript:\n\n{transcript}"},
        ],
        temperature=0.3,
        max_tokens=2000,
    )
    
    summary = response.choices[0].message.content or ""
    logger.info(f"Summary generation complete: summary_length={len(summary)} chars")
    
    return summary


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    reraise=True,
)
def generate_slide_content(transcript: str, summary: str) -> SlideContent:
    """Generate structured slide content from transcript and summary.

    Returns SlideContent dataclass. Raises SlideContentGenerationError on invalid JSON.
    """
    logger.info(f"Starting slide content generation: transcript_length={len(transcript)}, summary_length={len(summary)}")
    
    client = _get_client()
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SLIDES_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Create presentation slides based on this content.\n\n"
                    f"SUMMARY:\n{summary}\n\n"
                    f"FULL TRANSCRIPT:\n{transcript[:50000]}"  # Trim to fit context
                ),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
        max_tokens=4000,
    )

    raw = response.choices[0].message.content or ""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.error(f"GPT-4o returned invalid JSON: {e}", exc_info=True)
        raise SlideContentGenerationError(f"GPT-4o returned invalid JSON: {e}") from e

    if "title" not in data or "slides" not in data:
        logger.error(f"GPT-4o response missing required fields. Got keys: {list(data.keys())}")
        raise SlideContentGenerationError(
            f"GPT-4o response missing required fields. Got keys: {list(data.keys())}"
        )

    slides = []
    for s in data["slides"]:
        slides.append(
            Slide(
                title=s.get("title", "Untitled Slide"),
                bullet_points=s.get("bullet_points", []),
            )
        )

    result = SlideContent(title=data["title"], slides=slides)
    logger.info(f"Slide content generation complete: title={result.title}, num_slides={len(result.slides)}")
    
    return result
