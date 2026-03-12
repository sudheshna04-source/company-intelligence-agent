from pathlib import Path
from typing import Dict, List

from pptx import Presentation
from pptx.util import Inches, Pt


OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


def _add_title_slide_elements(slide, title: str, subtitle: str) -> None:
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(12.0), Inches(0.6))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title
    run.font.size = Pt(24)
    run.font.bold = True

    subtitle_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.9), Inches(12.0), Inches(0.4))
    tf2 = subtitle_box.text_frame
    p2 = tf2.paragraphs[0]
    run2 = p2.add_run()
    run2.text = subtitle
    run2.font.size = Pt(12)


def _add_bullets(slide, items: List[str], left: float, top: float, width: float, height: float) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True

    clean_items = [x for x in items if x and str(x).strip()]
    if not clean_items:
        clean_items = ["No material content available"]

    first = True
    for item in clean_items:
        if first:
            p = tf.paragraphs[0]
            first = False
        else:
            p = tf.add_paragraph()
        p.text = str(item)[:300]
        p.level = 0
        p.font.size = Pt(12)


def build_ppt(presentation_data: Dict) -> Dict:
    """
    Build a clean 4-slide PowerPoint from normalized presentation data.
    Returns metadata including output file path.
    """
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slides = presentation_data.get("slides", [])
    company_name = presentation_data.get("company_name", "company").strip() or "company"

    for slide_data in slides:
        slide = prs.slides.add_slide(prs.slide_layouts[6])

        _add_title_slide_elements(
            slide,
            slide_data.get("title", ""),
            slide_data.get("subtitle", ""),
        )

        _add_bullets(
            slide,
            slide_data.get("bullets_left", []),
            left=0.6,
            top=1.5,
            width=5.8,
            height=5.4,
        )

        _add_bullets(
            slide,
            slide_data.get("bullets_right", []),
            left=6.8,
            top=1.5,
            width=5.8,
            height=5.4,
        )

    safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in company_name.lower())
    output_path = OUTPUT_DIR / f"{safe_name}_digy4_deck.pptx"
    prs.save(output_path)

    return {
        "success": True,
        "output_path": str(output_path.resolve()),
        "filename": output_path.name,
        "slide_count": len(slides),
    }