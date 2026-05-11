from __future__ import annotations
# pyright: reportMissingImports=false, reportUnknownVariableType=false, reportUnknownParameterType=false, reportMissingParameterType=false, reportUnknownMemberType=false, reportAny=false, reportUnknownArgumentType=false

from io import BytesIO
import logging

from app.models import SlideContent
from app.services.themes import ThemeConfig, get_theme
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

logger = logging.getLogger(__name__)


class PptxGenerationError(Exception):
    pass


def _rgb(color: tuple[int, int, int]) -> RGBColor:
    return RGBColor(*color)


def _set_slide_background(slide, color: tuple[int, int, int]) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(color)


def _is_dark(color: tuple[int, int, int]) -> bool:
    r, g, b = color
    luminance = (0.299 * r) + (0.587 * g) + (0.114 * b)
    return luminance < 140


def _apply_title_style(shape, theme: ThemeConfig, *, size_pt: int, bold: bool, color: tuple[int, int, int]) -> None:
    text_frame = getattr(shape, "text_frame", None)
    if text_frame is None:
        return

    for paragraph in text_frame.paragraphs:
        if not paragraph.runs and paragraph.text:
            run = paragraph.add_run()
            run.text = paragraph.text
            paragraph.text = ""
        for run in paragraph.runs:
            run.font.name = theme.title_font
            run.font.size = Pt(size_pt)
            run.font.bold = bold
            run.font.color.rgb = _rgb(color)


def _apply_body_style(text_frame, bullets: list[str], theme: ThemeConfig) -> None:
    text_frame.clear()
    for index, bullet in enumerate(bullets):
        paragraph = text_frame.paragraphs[0] if index == 0 else text_frame.add_paragraph()
        paragraph.text = bullet
        paragraph.level = 0
        paragraph.space_before = Pt(6)
        paragraph.font.name = theme.body_font
        paragraph.font.size = Pt(theme.body_size_pt)
        paragraph.font.bold = False
        paragraph.font.color.rgb = _rgb(theme.text_color)


_TEXT_LEFT = 0.8
_TEXT_TOP = 1.8
_TEXT_WIDTH_FULL = 11.5
_TEXT_WIDTH_WITH_IMAGE = 6.2
_TEXT_HEIGHT = 5.0

_IMAGE_LEFT = 7.5
_IMAGE_TOP = 2.0
_IMAGE_WIDTH = 5.0
_IMAGE_MAX_HEIGHT = 5.0


def _add_image_to_slide(slide, image_bytes: bytes) -> None:
    try:
        pic = slide.shapes.add_picture(
            BytesIO(image_bytes),
            Inches(_IMAGE_LEFT),
            Inches(_IMAGE_TOP),
            width=Inches(_IMAGE_WIDTH),
        )
        if pic.height > Inches(_IMAGE_MAX_HEIGHT):
            pic.height = Inches(_IMAGE_MAX_HEIGHT)
    except Exception as exc:
        logger.warning("Failed to add image to slide: %s", exc)


def generate_pptx(content: SlideContent, output_path: str, theme: str = "corporate") -> str:
    try:
        selected_theme_name = theme if theme != "corporate" else content.theme
        selected_theme = get_theme(selected_theme_name)

        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

        title_layout = prs.slide_layouts[0]
        title_slide = prs.slides.add_slide(title_layout)
        _set_slide_background(title_slide, selected_theme.primary_color)
        if title_slide.shapes.title is not None:
            title_slide.shapes.title.text = content.title
            for paragraph in title_slide.shapes.title.text_frame.paragraphs:
                paragraph.alignment = PP_ALIGN.CENTER
            title_color = (255, 255, 255) if _is_dark(selected_theme.primary_color) else selected_theme.text_color
            _apply_title_style(
                title_slide.shapes.title,
                selected_theme,
                size_pt=selected_theme.title_size_pt,
                bold=True,
                color=title_color,
            )

        content_layout = prs.slide_layouts[1]
        for slide_data in content.slides[:19]:
            slide = prs.slides.add_slide(content_layout)
            _set_slide_background(slide, selected_theme.background_color)

            if slide.shapes.title is not None:
                slide.shapes.title.text = slide_data.title
                _apply_title_style(
                    slide.shapes.title,
                    selected_theme,
                    size_pt=max(selected_theme.title_size_pt - 4, 8),
                    bold=True,
                    color=selected_theme.primary_color,
                )

            has_image = slide_data.image_bytes is not None

            if has_image:
                body = slide.shapes.add_textbox(
                    Inches(_TEXT_LEFT),
                    Inches(_TEXT_TOP),
                    Inches(_TEXT_WIDTH_WITH_IMAGE),
                    Inches(_TEXT_HEIGHT),
                )
                text_frame = getattr(body, "text_frame", None)
                if text_frame is not None:
                    text_frame.word_wrap = True
                _add_image_to_slide(slide, slide_data.image_bytes)
            else:
                body = slide.placeholders[1]

            text_frame = getattr(body, "text_frame", None)
            if text_frame is not None:
                _apply_body_style(text_frame, slide_data.bullet_points, selected_theme)

            if slide_data.notes is not None:
                slide.notes_slide.notes_text_frame.text = slide_data.notes

        prs.save(output_path)
    except Exception as exc:
        raise PptxGenerationError(str(exc)) from exc

    logger.info(
        "PPTX generated: output_path=%s, slides=%s",
        output_path,
        len(prs.slides),
    )
    return output_path
