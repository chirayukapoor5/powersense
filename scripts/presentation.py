"""Generate the editable interview deck from the repository presentation source."""

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/presentation"
BG = RGBColor.from_string("F4F7F4")
INK = RGBColor.from_string("16332F")
TEAL = RGBColor.from_string("07685A")
MUTED = RGBColor.from_string("4D6561")


def text(slide, content, x, y, w, h, size, color=INK, bold=False):
    frame = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = 0
    para = frame.paragraphs[0]
    run = para.add_run()
    run.text = content
    run.font.name = "Aptos"
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold


def main():
    slides = json.loads((OUT / "slides.json").read_text(encoding="utf-8"))
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    deck.core_properties.title = "PowerSense Engineering Interview"
    for i, data in enumerate(slides, 1):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = BG
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, deck.slide_width, Inches(0.16))
        bar.fill.solid()
        bar.fill.fore_color.rgb = TEAL
        bar.line.fill.background()
        text(slide, data["title"], 0.75, 0.75, 11.75, 1.0, 49 if i == 1 else 34, bold=True)
        text(slide, data["subtitle"], 0.75, 1.77, 11.7, 1.15, 24, TEAL)
        if "image" in data:
            slide.shapes.add_picture(
                str(ROOT / data["image"]), Inches(0.75), Inches(2.79), width=Inches(9.15)
            )
            text(slide, data["body"][0], 10.08, 3.05, 2.35, 2.5, 17, MUTED)
        else:
            for j, line in enumerate(data["body"]):
                text(slide, line, 0.99, 3.02 + j * 0.78, 11.25, 0.72, 21 if i != 1 else 23)
                dot = slide.shapes.add_shape(
                    MSO_SHAPE.OVAL, Inches(0.75), Inches(3.23 + j * 0.78), Inches(0.075), Inches(0.075)
                )
                dot.fill.solid()
                dot.fill.fore_color.rgb = TEAL
                dot.line.fill.background()
        text(
            slide,
            f"PowerSense   /   Independent engineering portfolio                                  {i:02}",
            0.75,
            6.99,
            11.8,
            0.32,
            11,
            MUTED,
        )
        slide.notes_slide.notes_text_frame.text = data["notes"]
    deck.save(OUT / "powersense-interview.pptx")


if __name__ == "__main__":
    main()
