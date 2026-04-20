from __future__ import annotations
# pyright: reportMissingImports=false, reportUnknownVariableType=false, reportAny=false, reportUnknownMemberType=false, reportUntypedFunctionDecorator=false

from importlib import import_module
import os
import tempfile

import pytest
from app.models import Slide, SlideContent
from app.services.themes import get_theme
from pptx.dml.color import RGBColor
from app.services.pptx_gen import generate_pptx, PptxGenerationError


_TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
    b"\r\n\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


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


def test_generate_pptx_with_corporate_theme(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path, theme="corporate")
        prs = _presentation(output_path)
        assert len(prs.slides) == len(sample_slide_content.slides) + 1
    finally:
        os.unlink(output_path)


def test_generate_pptx_with_dark_theme(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path, theme="dark")
        prs = _presentation(output_path)

        title_slide = prs.slides[0]
        expected_color = RGBColor(*get_theme("dark").primary_color)
        assert title_slide.background.fill.fore_color.rgb == expected_color
    finally:
        os.unlink(output_path)


@pytest.mark.parametrize(
    "theme",
    ["corporate", "creative", "minimal", "dark", "academic"],
)
def test_generate_pptx_with_each_theme(sample_slide_content: SlideContent, theme: str):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path, theme=theme)
        prs = _presentation(output_path)
        assert len(prs.slides) == len(sample_slide_content.slides) + 1
    finally:
        os.unlink(output_path)


def test_generate_pptx_with_image_bytes():
    content = SlideContent(
        title="Presentation",
        slides=[
            Slide(
                title="Image Slide",
                bullet_points=["Point"],
                image_bytes=_TINY_PNG,
            )
        ],
    )
    output_path = _make_output_path()

    try:
        _ = generate_pptx(content, output_path)
        prs = _presentation(output_path)
        image_slide = prs.slides[1]
        picture_shapes = [shape for shape in image_slide.shapes if shape.shape_type == 13]
        assert len(picture_shapes) == 1
    finally:
        os.unlink(output_path)


def test_generate_pptx_default_theme_is_corporate(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path)
        prs = _presentation(output_path)
        assert len(prs.slides) == len(sample_slide_content.slides) + 1
    finally:
        os.unlink(output_path)


def test_slide_with_notes_adds_notes_text():
    content = SlideContent(
        title="Presentation",
        slides=[
            Slide(
                title="Slide with Notes",
                bullet_points=["Point"],
                notes="Speaker note content",
            )
        ],
    )
    output_path = _make_output_path()

    try:
        _ = generate_pptx(content, output_path)
        prs = _presentation(output_path)
        assert prs.slides[1].notes_slide.notes_text_frame.text == "Speaker note content"
    finally:
        os.unlink(output_path)


def test_theme_from_content_object(sample_slide_content: SlideContent):
    sample_slide_content.theme = "dark"
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path)
        prs = _presentation(output_path)
        expected_color = RGBColor(*get_theme("dark").primary_color)
        assert prs.slides[0].background.fill.fore_color.rgb == expected_color
    finally:
        os.unlink(output_path)


def test_generate_pptx_creative_theme_produces_valid_pptx(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path, theme="creative")
        prs = _presentation(output_path)
        assert len(prs.slides) == len(sample_slide_content.slides) + 1
        title_slide = prs.slides[0]
        expected_color = RGBColor(*get_theme("creative").primary_color)
        assert title_slide.background.fill.fore_color.rgb == expected_color
    finally:
        os.unlink(output_path)


def test_generate_pptx_minimal_theme_produces_valid_pptx(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path, theme="minimal")
        prs = _presentation(output_path)
        assert len(prs.slides) == len(sample_slide_content.slides) + 1
        title_slide = prs.slides[0]
        expected_color = RGBColor(*get_theme("minimal").primary_color)
        assert title_slide.background.fill.fore_color.rgb == expected_color
    finally:
        os.unlink(output_path)


def test_generate_pptx_academic_theme_produces_valid_pptx(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path, theme="academic")
        prs = _presentation(output_path)
        assert len(prs.slides) == len(sample_slide_content.slides) + 1
        title_slide = prs.slides[0]
        expected_color = RGBColor(*get_theme("academic").primary_color)
        assert title_slide.background.fill.fore_color.rgb == expected_color
    finally:
        os.unlink(output_path)


def test_generate_pptx_no_theme_arg_defaults_to_corporate(sample_slide_content: SlideContent):
    output_path = _make_output_path()

    try:
        _ = generate_pptx(sample_slide_content, output_path)
        prs = _presentation(output_path)
        title_slide = prs.slides[0]
        expected_color = RGBColor(*get_theme("corporate").primary_color)
        assert title_slide.background.fill.fore_color.rgb == expected_color
    finally:
        os.unlink(output_path)


def test_generate_pptx_with_image_bytes_no_crash():
    content = SlideContent(
        title="Image Deck",
        slides=[
            Slide(
                title="Slide With Image",
                bullet_points=["First point", "Second point"],
                image_bytes=_TINY_PNG,
            ),
            Slide(
                title="Slide Without Image",
                bullet_points=["Point A"],
            ),
        ],
    )
    output_path = _make_output_path()

    try:
        _ = generate_pptx(content, output_path)
        prs = _presentation(output_path)
        assert len(prs.slides) == 3
        image_slide = prs.slides[1]
        picture_shapes = [shape for shape in image_slide.shapes if shape.shape_type == 13]
        assert len(picture_shapes) == 1
    finally:
        os.unlink(output_path)


def test_generate_pptx_with_empty_slides_list_no_crash():
    content = SlideContent(title="Empty Presentation", slides=[])
    output_path = _make_output_path()

    try:
        _ = generate_pptx(content, output_path)
        prs = _presentation(output_path)
        assert len(prs.slides) == 1
    finally:
        os.unlink(output_path)


def test_generate_pptx_with_notes_includes_notes():
    content = SlideContent(
        title="Notes Test",
        slides=[
            Slide(
                title="Slide 1",
                bullet_points=["Point 1"],
                notes="Speaker note for slide 1",
            ),
            Slide(
                title="Slide 2",
                bullet_points=["Point 2"],
                notes="Speaker note for slide 2",
            ),
        ],
    )
    output_path = _make_output_path()

    try:
        _ = generate_pptx(content, output_path)
        prs = _presentation(output_path)
        assert prs.slides[1].notes_slide.notes_text_frame.text == "Speaker note for slide 1"
        assert prs.slides[2].notes_slide.notes_text_frame.text == "Speaker note for slide 2"
    finally:
        os.unlink(output_path)
