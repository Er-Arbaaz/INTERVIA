
import os

import pdfplumber
from docx import Document


def _extract_page_columns(page):
    """Extract a two-column page in reading order when columns are detectable."""
    words = page.extract_words()

    if not words:
        return ""

    # Find a substantial horizontal gap between text columns.
    x_positions = sorted(set(round(word["x0"], 1) for word in words))
    gaps = [
        (x_positions[index + 1] - x_positions[index],
         (x_positions[index + 1] + x_positions[index]) / 2)
        for index in range(len(x_positions) - 1)
    ]

    significant_gaps = [
        (gap, midpoint)
        for gap, midpoint in gaps
        if gap >= page.width * 0.12
    ]

    if not significant_gaps:
        return page.extract_text(x_tolerance=2, y_tolerance=3) or ""

    # Use the largest meaningful gap as the column boundary.
    _, boundary = max(significant_gaps, key=lambda item: item[0])

    left_words = [word for word in words if word["x1"] <= boundary]
    right_words = [word for word in words if word["x0"] >= boundary]

    # Avoid splitting ordinary single-column content.
    if not left_words or not right_words:
        return page.extract_text(x_tolerance=2, y_tolerance=3) or ""

    left = page.crop(
        (0, 0, boundary, page.height),
        strict=False
    ).extract_text(x_tolerance=2, y_tolerance=3) or ""

    right = page.crop(
        (boundary, 0, page.width, page.height),
        strict=False
    ).extract_text(x_tolerance=2, y_tolerance=3) or ""

    return "\n\n".join(part.strip() for part in (left, right) if part.strip())


def extract_pdf_text(file_path: str) -> str:
    pages_text = []

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = _extract_page_columns(page)
            if page_text.strip():
                pages_text.append(page_text.strip())

    extracted_text = "\n\n".join(pages_text).strip()

    if not extracted_text:
        raise ValueError("No readable text could be extracted from the PDF.")

    return extracted_text


def extract_docx_text(file_path: str) -> str:
    document = Document(file_path)
    content = []

    for paragraph in document.paragraphs:
        value = paragraph.text.strip()
        if value:
            content.append(value)

    for table in document.tables:
        for row in table.rows:
            cells = [
                cell.text.strip().replace("\n", " ")
                for cell in row.cells
            ]
            cells = [cell for cell in cells if cell]

            if cells:
                content.append(" | ".join(cells))

    extracted_text = "\n".join(content).strip()

    if not extracted_text:
        raise ValueError("No readable text could be extracted from the DOCX file.")

    return extracted_text


def extract_resume_text(file_path: str, filename: str) -> str:
    extension = os.path.splitext(filename)[1].lower()

    if extension == ".pdf":
        return extract_pdf_text(file_path)

    if extension == ".docx":
        return extract_docx_text(file_path)

    raise ValueError("Unsupported file type. Only PDF and DOCX files are supported.")
