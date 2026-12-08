import io

import pytest
from pypdf import PdfReader

from travelplanner.export import BODY_SIZE, markdown_to_pdf


def _pdf_text(pdf: bytes) -> str:
    reader = PdfReader(io.BytesIO(pdf))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def test_markdown_to_pdf_returns_readable_pdf():
    pdf = markdown_to_pdf("# Kyoto in Spring\n\nDay 1: temples.")
    assert pdf.startswith(b"%PDF-")
    assert "Kyoto in Spring" in _pdf_text(pdf)
    assert "Day 1: temples." in _pdf_text(pdf)


def test_pdf_renders_bullets_and_unicode():
    pdf = markdown_to_pdf(
        "- **Temple:** about ¥500\n- Walk the Philosopher’s Path — 2–3 hours"
    )
    text = _pdf_text(pdf)
    assert "•" in text
    assert "¥500" in text
    assert "Philosopher’s Path" in text
    assert "2–3 hours" in text


def test_pdf_renders_markdown_tables():
    pdf = markdown_to_pdf("| Day | Plan |\n|---|---|\n| 1 | Temples |\n| 2 | Food |")
    text = _pdf_text(pdf)
    assert "Temples" in text
    assert "Food" in text
    assert not any(line.strip().startswith("|") for line in text.splitlines())


def test_pdf_lays_out_table_cells_in_rows():
    pdf = markdown_to_pdf("| Day | Plan |\n|---|---|\n| 1 | Temples |\n| 2 | Food |")
    lines = [line.strip() for line in _pdf_text(pdf).splitlines() if line.strip()]
    assert any("Day" in line and "Plan" in line for line in lines)
    assert any("1" in line and "Temples" in line for line in lines)
    assert any("2" in line and "Food" in line for line in lines)


def test_pdf_preserves_fenced_code_blocks():
    pdf = markdown_to_pdf("```\nDay 1 -> Day 2\n```")
    assert "Day 1 -> Day 2" in _pdf_text(pdf)


def test_pdf_paginates_and_numbers_pages():
    markdown = "\n\n".join(
        f"Paragraph {index} " + "word " * 60 for index in range(40)
    )
    reader = PdfReader(io.BytesIO(markdown_to_pdf(markdown)))
    assert len(reader.pages) >= 2
    for number, page in enumerate(reader.pages, start=1):
        assert f"Page {number} of {len(reader.pages)}" in (page.extract_text() or "")


def test_pdf_wraps_long_unbroken_urls():
    url = "https://example.com/" + "a" * 120
    pdf = markdown_to_pdf(f"Source: {url}")
    assert "example.com" in _pdf_text(pdf)


def test_table_after_heading_uses_body_text_size():
    pdf = markdown_to_pdf("## Itinerary\n\n| Day | Plan |\n|---|---|\n| 1 | Temples |")
    sizes: dict[str, float] = {}

    def record(text, cm, tm, font_dict, font_size):
        if text.strip():
            sizes.setdefault(text.strip(), font_size)

    PdfReader(io.BytesIO(pdf)).pages[0].extract_text(visitor_text=record)
    assert sizes["Temples"] == pytest.approx(BODY_SIZE)
