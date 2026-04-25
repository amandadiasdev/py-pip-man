"""
Generic PDF text utilities.

Layout-agnostic helpers that manipulate text for placement on a reportlab
canvas. Kept separate from report_pdf.py so they can be reused.
"""

from reportlab.lib.units import mm


def wrap_text(text, max_length):
    """
    Splits a string into lines no longer than max_length characters.

    Words that exceed max_length on their own are placed on a line by
    themselves; no word is ever split mid-character.

    Args:
        text: Text to be wrapped.
        max_length: Maximum number of characters per line.

    Returns:
        List of strings, one per line.
    """
    words = str(text).split()
    lines = []
    current = ""

    for word in words:
        candidate = word if not current else f"{current} {word}"
        fits_current_line = len(candidate) <= max_length

        if fits_current_line:
            current = candidate
            continue

        if current:
            lines.append(current)
        current = word

    if current:
        lines.append(current)

    return lines


def write_text_block(pdf, x, y, text, max_length=90, line_spacing=6):
    """
    Writes a wrapped text block to the PDF.

    Args:
        pdf: reportlab canvas object.
        x: Starting horizontal position in points.
        y: Starting vertical position in points.
        text: Text to write.
        max_length: Maximum characters per line.
        line_spacing: Spacing between lines, in mm.

    Returns:
        New y coordinate after the last written line.
    """
    lines = wrap_text(text, max_length)

    updated_y = y
    for line in lines:
        pdf.drawString(x, updated_y, line)
        updated_y -= line_spacing * mm

    return updated_y
