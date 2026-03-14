from __future__ import annotations

from importlib import import_module
import logging

from app.models import SlideContent

logger = logging.getLogger(__name__)


class PptxGenerationError(Exception):
    pass


def generate_pptx(content: SlideContent, output_path: str) -> str:
    try:
        presentation_cls = import_module("pptx").Presentation
        inches = import_module("pptx.util").Inches

        prs = presentation_cls()
        prs.slide_width = inches(13.333)
        prs.slide_height = inches(7.5)

        title_layout = prs.slide_layouts[0]
        title_slide = prs.slides.add_slide(title_layout)
        if title_slide.shapes.title is not None:
            title_slide.shapes.title.text = content.title

        content_layout = prs.slide_layouts[1]
        for slide_data in content.slides:
            slide = prs.slides.add_slide(content_layout)
            if slide.shapes.title is not None:
                slide.shapes.title.text = slide_data.title

            body = slide.placeholders[1]
            text_frame = getattr(body, "text_frame", None)
            if text_frame is None:
                continue
            text_frame.clear()

            if slide_data.bullet_points:
                text_frame.paragraphs[0].text = slide_data.bullet_points[0]
                for point in slide_data.bullet_points[1:]:
                    paragraph = text_frame.add_paragraph()
                    paragraph.text = point

        prs.save(output_path)
    except Exception as exc:
        raise PptxGenerationError(str(exc)) from exc

    logger.info(
        "PPTX generated: output_path=%s, slides=%s",
        output_path,
        len(prs.slides),
    )
    return output_path
