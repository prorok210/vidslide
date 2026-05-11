"""Summarization and slide content generation using DeepSeek."""

from __future__ import annotations

import json
import logging

from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.models import Slide, SlideContent
from app.services.deepseek import get_client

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
    {
      "title": "Slide Title", 
      "bullet_points": ["Point 1", "Point 2", "Point 3"],
      "image_prompt": null
    }
  ]
}

Rules:
- Create 5-15 slides depending on content length
- Each slide: 3-6 bullet points
- Bullet points: 1-2 sentences max, concise
- First slide should be an overview/introduction
- Last slide should be key takeaways
- Write text in the language of the transcript
- For all slides, `image_prompt` MUST be null."""


class SlideContentGenerationError(Exception):
    pass


UNSPLASH_QUERY_PROMPT = """You are helping find relevant background images for presentation slides.
For each slide below, generate a single concise English search query (2-5 words)
that would find a high-quality background photo on Unsplash.

The query should describe the visual subject of the slide, NOT abstract concepts.
Prefer concrete, visual terms: "team meeting office" not "teamwork productivity".
Skip filler words like "concept", "illustration", "diagram".

Return ONLY a JSON array of strings, one query per slide in order.
Example: ["solar panel field", "electric car charging", "wind turbine farm"]"""


def generate_unsplash_queries(slides: list[Slide]) -> list[str]:
    """Generate one English Unsplash search query per slide using DeepSeek."""
    if not slides:
        return []

    slide_texts = []
    for i, s in enumerate(slides):
        content = f"{i+1}. {s.title}"
        if s.bullet_points:
            content += " | " + " | ".join(s.bullet_points[:2])
        slide_texts.append(content)

    prompt = "Generate Unsplash queries for these slides:\n\n" + "\n".join(slide_texts)

    client = get_client()
    response = client.chat.completions.create(
        model=settings.deepseek_model,
        messages=[
            {"role": "system", "content": UNSPLASH_QUERY_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
        max_tokens=500,
        response_format={"type": "json_object"},
    )

    raw = response.choices[0].message.content or ""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("DeepSeek returned invalid JSON for Unsplash queries, falling back")
        return []

    queries: list[str] = []
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list):
                queries = [str(q) for q in v]
                break
    elif isinstance(data, list):
        queries = [str(q) for q in data]

    logger.info("Generated %d Unsplash queries for %d slides", len(queries), len(slides))
    return queries


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    reraise=True,
)
def generate_summary(transcript: str) -> str:
    """Generate a 3-5 paragraph summary from transcript text."""
    logger.info(f"Starting summary generation: transcript_length={len(transcript)} chars")

    client = get_client()
    response = client.chat.completions.create(
        model=settings.deepseek_model,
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
    logger.info(
        f"Starting slide content generation: transcript_length={len(transcript)}, "
        f"summary_length={len(summary)}"
    )

    client = get_client()
    response = client.chat.completions.create(
        model=settings.deepseek_model,
        messages=[
            {"role": "system", "content": SLIDES_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Create presentation slides based on this content.\n\n"
                    f"SUMMARY:\n{summary}\n\n"
                    f"FULL TRANSCRIPT:\n{transcript[:50000]}"
                ),
            },
        ],
        temperature=0.3,
        max_tokens=4000,
        response_format={"type": "json_object"},
    )

    raw = response.choices[0].message.content or ""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.error(f"DeepSeek returned invalid JSON: {e}", exc_info=True)
        raise SlideContentGenerationError(f"DeepSeek returned invalid JSON: {e}") from e

    if "title" not in data or "slides" not in data:
        logger.error(f"DeepSeek response missing required fields. Got keys: {list(data.keys())}")
        raise SlideContentGenerationError(
            f"DeepSeek response missing required fields. Got keys: {list(data.keys())}"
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
    logger.info(
        f"Slide content generation complete: title={result.title}, num_slides={len(result.slides)}"
    )

    return result
