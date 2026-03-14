from __future__ import annotations

from importlib import import_module
import os
import tempfile

from app.models import Slide, SlideContent
from app.services.pptx_gen import generate_pptx, PptxGenerationError


def _make_output_path() -> str:
    with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as tmp:
        return tmp.name


def _presentation(path: str):
    presentation_cls = import_module("pptx").Presentation
    return presentation_cls(path)


def _inches(value: float):
    return import_module("pptx.util").Inches(value)


def test_generate_pptx_returns_output_path(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        result = generate_pptx(sample_slide_content, output_path)
        assert result == output_path
        assert isinstance(result, str)
    finally:
        os.unlink(output_path)


def test_title_slide_has_presentation_title_and_no_bullets(
    sample_slide_content: SlideContent,
):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path)
        prs = _presentation(output_path)

        first_slide = prs.slides[0]
        assert first_slide.shapes.title is not None
        assert first_slide.shapes.title.text == sample_slide_content.title

        non_title_texts: list[str] = []
        for shape in first_slide.shapes:
            if shape == first_slide.shapes.title:
                continue
            if getattr(shape, "has_text_frame", False):
                text_frame = getattr(shape, "text_frame", None)
                if text_frame is not None:
                    non_title_texts.append(str(getattr(text_frame, "text", "")).strip())

        assert all(text == "" for text in non_title_texts)
    finally:
        os.unlink(output_path)


def test_content_slides_have_titles_and_bullet_paragraphs(
    sample_slide_content: SlideContent,
):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path)
        prs = _presentation(output_path)

        for idx, expected_slide in enumerate(sample_slide_content.slides, start=1):
            slide = prs.slides[idx]
            assert slide.shapes.title is not None
            assert slide.shapes.title.text == expected_slide.title

            body = slide.placeholders[1]
            text_frame = getattr(body, "text_frame", None)
            assert text_frame is not None
            paragraph_texts = [
                line for line in str(getattr(text_frame, "text", "")).splitlines()
                if line.strip() != ""
            ]
            assert paragraph_texts == expected_slide.bullet_points
    finally:
        os.unlink(output_path)


def test_slide_count_is_title_slide_plus_content_slides(
    sample_slide_content: SlideContent,
):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path)
        prs = _presentation(output_path)

        assert len(prs.slides) == len(sample_slide_content.slides) + 1
    finally:
        os.unlink(output_path)


def test_presentation_uses_16_by_9_aspect_ratio(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path)
        prs = _presentation(output_path)

        slide_width = prs.slide_width
        assert slide_width is not None
        assert abs(int(slide_width) - int(_inches(13.333))) <= 1
        assert prs.slide_height == _inches(7.5)
    finally:
        os.unlink(output_path)


def test_empty_bullet_points_creates_title_only_slide():
    content = SlideContent(
        title="Presentation",
        slides=[Slide(title="Only Title", bullet_points=[])],
    )
    output_path = _make_output_path()

    try:
        _ = generate_pptx(content, output_path)
        prs = _presentation(output_path)

        slide = prs.slides[1]
        assert slide.shapes.title is not None
        assert slide.shapes.title.text == "Only Title"

        body = slide.placeholders[1]
        text_frame = getattr(body, "text_frame", None)
        assert text_frame is not None
        paragraph_texts = [
            line for line in str(getattr(text_frame, "text", "")).splitlines()
            if line.strip() != ""
        ]
        assert paragraph_texts == []
    finally:
        os.unlink(output_path)


def test_generated_output_is_valid_pptx_file(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path)
        prs = _presentation(output_path)

        assert len(prs.slides) > 0
    finally:
        os.unlink(output_path)


def test_pptx_generation_error_type_exists():
    assert issubclass(PptxGenerationError, Exception)
