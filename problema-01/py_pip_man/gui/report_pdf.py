"""
PDF report generator for the GUI export flow.

Orchestrates page layout, section rendering, and page breaks for the
analysis report. Column/table rendering is split into two blocks:
standard dependencies (declared, ghost, zombie, missing, unused) and
outdated dependencies (with the latest available version shown).
"""

import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from py_pip_man.gui.pdf_constants import (
    CONTENT_TOP_FIRST_PAGE,
    CONTENT_TOP_NEW_PAGE,
    FONT_BOLD,
    FONT_ITALIC,
    FONT_REGULAR,
    FOOTER_LABEL,
    FOOTER_RULE_Y,
    FOOTER_TEXT_Y,
    HEADER_RULE_Y_FROM_TOP,
    LOGO_FALLBACK_TEXT,
    LOGO_HEIGHT,
    LOGO_WIDTH,
    LOGO_X,
    LOGO_Y_FROM_TOP,
    MIN_Y_FOR_GRAPH,
    MIN_Y_FOR_ROW,
    MIN_Y_FOR_SECTION,
    OUT_COL_AGE_END,
    OUT_COL_INSTALLED,
    OUT_COL_LATEST,
    OUT_COL_NAME,
    OUT_COL_SIZE_END,
    OUT_NAME_WRAP,
    PAGE_MARGIN,
    PATH_WRAP,
    PLACEHOLDER,
    REPORT_TITLE,
    RULE_BLOCK_SEPARATOR,
    RULE_FOOTER,
    RULE_HEADER,
    RULE_TABLE_HEADER,
    SIZE_BODY,
    SIZE_FOOTER,
    SIZE_LOGO_FALLBACK,
    SIZE_SECTION,
    SIZE_TABLE,
    SIZE_TITLE,
    SPACE_AFTER_HEADER_RULE,
    SPACE_AFTER_SECTION_TITLE,
    SPACE_AFTER_SUMMARY,
    SPACE_BELOW_HEADER_RULE,
    SPACE_BETWEEN_BLOCKS,
    SPACE_BETWEEN_BODY_LINES,
    SPACE_BETWEEN_TABLE_ROWS,
    STD_COL_AGE_END,
    STD_COL_NAME,
    STD_COL_SIZE_END,
    STD_COL_STATUS,
    STD_NAME_WRAP,
    TITLE_Y_FROM_TOP,
)
from py_pip_man.gui.pdf_utils import wrap_text, write_text_block

# Page frame (header, footer, page break)

def draw_pdf_header(pdf, width, height, logo_path):
    """
    Draws the top header: logo (or fallback text) and report title.
    """
    logo_drawn = _try_draw_logo(pdf, height, logo_path)

    if not logo_drawn:
        pdf.setFont(FONT_BOLD, SIZE_LOGO_FALLBACK)
        pdf.drawString(PAGE_MARGIN, height - TITLE_Y_FROM_TOP, LOGO_FALLBACK_TEXT)

    pdf.setFillColorRGB(0, 0, 0)
    pdf.setFont(FONT_BOLD, SIZE_TITLE)
    pdf.drawRightString(width - PAGE_MARGIN, height - TITLE_Y_FROM_TOP, REPORT_TITLE)

    _draw_rule(pdf, width, height - HEADER_RULE_Y_FROM_TOP, thickness=RULE_HEADER)


def draw_pdf_footer(pdf, width):
    """
    Draws the bottom footer: generation timestamp and tool label.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d at %H:%M:%S")

    _draw_rule(pdf, width, FOOTER_RULE_Y, thickness=RULE_FOOTER)

    pdf.setFont(FONT_ITALIC, SIZE_FOOTER)
    pdf.drawString(PAGE_MARGIN, FOOTER_TEXT_Y, f"Generated on: {timestamp}")
    pdf.drawRightString(width - PAGE_MARGIN, FOOTER_TEXT_Y, FOOTER_LABEL)


def start_new_page(pdf, width, height, logo_path):
    """
    Closes the current page and starts a new one with a fresh header.

    Returns the y coordinate just below the header, where callers may
    continue rendering content.
    """
    draw_pdf_footer(pdf, width)
    pdf.showPage()
    draw_pdf_header(pdf, width, height, logo_path)
    return height - CONTENT_TOP_NEW_PAGE


# Low-level drawing helpers

def _try_draw_logo(pdf, height, logo_path):
    """
    Attempts to render the logo image. Returns True on success.
    """
    logo_path_is_valid = bool(logo_path) and os.path.exists(logo_path)
    if not logo_path_is_valid:
        return False

    try:
        pdf.drawImage(
            logo_path,
            LOGO_X,
            height - LOGO_Y_FROM_TOP,
            width=LOGO_WIDTH,
            height=LOGO_HEIGHT,
            preserveAspectRatio=True,
        )
        return True
    except OSError:
        return False


def _draw_rule(pdf, width, y, thickness):
    """
    Draws a horizontal rule across the content area at a given y.
    """
    pdf.setLineWidth(thickness)
    pdf.line(PAGE_MARGIN, y, width - PAGE_MARGIN, y)


def _draw_section_title(pdf, y, title):
    """
    Draws a bold section title and returns the updated y.
    """
    pdf.setFont(FONT_BOLD, SIZE_SECTION)
    pdf.drawString(PAGE_MARGIN, y, title)
    new_y = y - SPACE_AFTER_SECTION_TITLE * mm
    return new_y



# Table blocks

def _draw_standard_header(pdf, y):
    """
    Draws the column header for the standard dependency block.
    """
    pdf.setFont(FONT_BOLD, SIZE_TABLE)
    pdf.drawString(STD_COL_NAME, y, "DEPENDENCY")
    pdf.drawString(STD_COL_STATUS, y, "STATUS")
    pdf.drawRightString(STD_COL_SIZE_END, y, "SIZE (KB)")
    pdf.drawRightString(STD_COL_AGE_END, y, "AGE (DAYS)")
    return y


def _draw_standard_row(pdf, y, row):
    """
    Draws a single row for the standard dependency block.
    """
    name = str(row.get("name", "-"))
    wrapped = wrap_text(name, STD_NAME_WRAP)
    row_height = _row_height_from_wrapped(wrapped)

    _draw_wrapped_name(pdf, STD_COL_NAME, y, wrapped)

    pdf.drawString(STD_COL_STATUS, y, str(row.get("status", "-")).upper())
    pdf.drawRightString(STD_COL_SIZE_END, y, str(row.get("size_kb", "-")))
    pdf.drawRightString(STD_COL_AGE_END, y, str(row.get("age_days", "-")))

    return y - row_height


def _draw_outdated_header(pdf, y):
    """
    Draws the column header for the outdated dependency block.
    """
    pdf.setFont(FONT_BOLD, SIZE_TABLE)
    pdf.drawString(OUT_COL_NAME, y, "DEPENDENCY")
    pdf.drawString(OUT_COL_INSTALLED, y, "INSTALLED")
    pdf.drawString(OUT_COL_LATEST, y, "LATEST")
    pdf.drawRightString(OUT_COL_SIZE_END, y, "SIZE (KB)")
    pdf.drawRightString(OUT_COL_AGE_END, y, "AGE (DAYS)")
    return y


def _draw_outdated_row(pdf, y, row):
    """
    Draws a single row for the outdated dependency block.
    """
    name = str(row.get("name", "-"))
    wrapped = wrap_text(name, OUT_NAME_WRAP)
    row_height = _row_height_from_wrapped(wrapped)

    _draw_wrapped_name(pdf, OUT_COL_NAME, y, wrapped)

    pdf.drawString(OUT_COL_INSTALLED, y, str(row.get("installed_version") or "-"))
    pdf.drawString(OUT_COL_LATEST, y, str(row.get("latest_version") or "-"))
    pdf.drawRightString(OUT_COL_SIZE_END, y, str(row.get("size_kb", "-")))
    pdf.drawRightString(OUT_COL_AGE_END, y, str(row.get("age_days", "-")))

    return y - row_height


def _draw_wrapped_name(pdf, x, y, wrapped_lines):
    """
    Draws the wrapped dependency name column starting at (x, y).
    """
    current_y = y
    for line in wrapped_lines:
        pdf.drawString(x, current_y, line)
        current_y -= SPACE_BETWEEN_TABLE_ROWS * mm


def _row_height_from_wrapped(wrapped_lines):
    """
    Computes the total vertical space a row occupies based on how many
    lines the name column wrapped into.
    """
    line_count = max(len(wrapped_lines), 1)
    height = line_count * SPACE_BETWEEN_TABLE_ROWS * mm
    return height


def _draw_block_header(pdf, width, y, header_fn):
    """
    Draws a block's column header, the rule beneath it, and resets the
    font for row content. Returns the y below the rule.
    """
    y = header_fn(pdf, y)
    y -= SPACE_AFTER_HEADER_RULE * mm
    _draw_rule(pdf, width, y, thickness=RULE_TABLE_HEADER)
    y -= SPACE_BELOW_HEADER_RULE * mm
    pdf.setFont(FONT_REGULAR, SIZE_TABLE)
    return y


def _draw_block(pdf, width, height, y, rows, logo_path, header_fn, row_fn, wrap_width):
    """
    Renders a sequence of rows under its column header, handling page
    breaks by redrawing the block's own header on the new page.

    Args:
        pdf, width, height, logo_path: page context.
        y: current vertical cursor.
        rows: list of row dicts.
        header_fn: callable(pdf, y) -> y that draws the column header.
        row_fn: callable(pdf, y, row) -> y that draws one row.
        wrap_width: max characters per line in the name column; used only
                    to compute row height before drawing.

    Returns:
        Updated y after the last row.
    """
    y = _draw_block_header(pdf, width, y, header_fn)

    for row in rows:
        wrapped = wrap_text(str(row.get("name", "-")), wrap_width)
        row_height = _row_height_from_wrapped(wrapped)

        needs_break = y - row_height < MIN_Y_FOR_ROW
        if needs_break:
            y = start_new_page(pdf, width, height, logo_path)
            y = _draw_block_header(pdf, width, y, header_fn)

        y = row_fn(pdf, y, row)

    return y


# Section renderers

def _render_analysis_info(pdf, y, report_data):
    """
    Renders the "Analysis Information" section (type, name, path).
    """
    y = _draw_section_title(pdf, y, "Analysis Information")

    pdf.setFont(FONT_REGULAR, SIZE_BODY)

    analysis_type = report_data.get("analysis_type", PLACEHOLDER)
    analyzed_name = report_data.get("analyzed_name", PLACEHOLDER)
    analyzed_path = report_data.get("analyzed_path", PLACEHOLDER)

    pdf.drawString(PAGE_MARGIN, y, f"Analysis type: {analysis_type}")
    y -= SPACE_BETWEEN_BODY_LINES * mm

    pdf.drawString(PAGE_MARGIN, y, f"Project/File analyzed: {analyzed_name}")
    y -= SPACE_BETWEEN_BODY_LINES * mm

    y = write_text_block(
        pdf,
        PAGE_MARGIN,
        y,
        f"Analyzed path: {analyzed_path}",
        max_length=PATH_WRAP,
        line_spacing=SPACE_BETWEEN_TABLE_ROWS,
    )

    y -= SPACE_AFTER_HEADER_RULE * mm
    return y


def _render_summary(pdf, y, counters):
    """
    Renders the "Summary" section with counter lines.
    """
    y = _draw_section_title(pdf, y, "Summary")

    pdf.setFont(FONT_REGULAR, SIZE_BODY)

    summary_lines = _build_summary_lines(counters)
    for line in summary_lines:
        pdf.drawString(PAGE_MARGIN, y, line)
        y -= SPACE_BETWEEN_TABLE_ROWS * mm

    y -= SPACE_AFTER_SUMMARY * mm
    return y


def _build_summary_lines(counters):
    """
    Builds the list of textual summary lines from a counters dict.
    """
    entries = [
        ("Total dependencies", "all"),
        ("Declared", "declared"),
        ("Ghost", "ghost"),
        ("Zombie", "zombie"),
        ("Missing", "missing"),
        ("Unused", "unused"),
        ("Outdated", "outdated"),
    ]
    lines = [f"{label}: {counters.get(key, 0)}" for label, key in entries]
    return lines


def _render_table_section(pdf, width, height, y, rows, logo_path):
    """
    Renders "Dependency Details" followed by the outdated block.
    """
    outdated_rows = [r for r in rows if r.get("status") == "outdated"]
    standard_rows = [r for r in rows if r.get("status") != "outdated"]

    y = _draw_section_title(pdf, y, "Dependency Details")
    y = _draw_block(
        pdf,
        width,
        height,
        y,
        standard_rows,
        logo_path,
        header_fn=_draw_standard_header,
        row_fn=_draw_standard_row,
        wrap_width=STD_NAME_WRAP,
    )

    if not outdated_rows:
        return y

    y = _render_outdated_separator(pdf, width, height, y, logo_path)
    y = _draw_section_title(pdf, y, "Outdated Dependencies")
    y = _draw_block(
        pdf,
        width,
        height,
        y,
        outdated_rows,
        logo_path,
        header_fn=_draw_outdated_header,
        row_fn=_draw_outdated_row,
        wrap_width=OUT_NAME_WRAP,
    )

    return y


def _render_outdated_separator(pdf, width, height, y, logo_path):
    """
    Draws the separator between the standard and outdated blocks, or a
    page break if there is no room left on the current page.
    """
    y -= SPACE_BETWEEN_BLOCKS * mm

    too_close_to_footer = y < MIN_Y_FOR_SECTION
    if too_close_to_footer:
        y = start_new_page(pdf, width, height, logo_path)
        return y

    _draw_rule(pdf, width, y, thickness=RULE_BLOCK_SEPARATOR)
    y -= SPACE_AFTER_SECTION_TITLE * mm
    return y


def _render_graph_section(pdf, width, height, y, graph, logo_path):
    """
    Renders the "Graph Information" section, breaking to a new page if
    space is tight.
    """
    y -= SPACE_AFTER_SECTION_TITLE * mm

    graph_fits_on_page = y >= MIN_Y_FOR_GRAPH
    if not graph_fits_on_page:
        y = start_new_page(pdf, width, height, logo_path)

    y = _draw_section_title(pdf, y, "Graph Information")

    pdf.setFont(FONT_REGULAR, SIZE_BODY)

    try:
        nodes = graph.number_of_nodes()
        edges = graph.number_of_edges()
        pdf.drawString(PAGE_MARGIN, y, f"Number of nodes: {nodes}")
        y -= SPACE_BETWEEN_TABLE_ROWS * mm
        pdf.drawString(PAGE_MARGIN, y, f"Number of edges: {edges}")
    except AttributeError:
        pdf.drawString(PAGE_MARGIN, y, "Graph information unavailable.")

    return y


# Public entry point

def generate_pdf_report(pdf_path, logo_path, report_data):
    """
    Generates the full PDF report for an analysis run.

    Args:
        pdf_path: Destination path for the generated PDF.
        logo_path: Path to the logo image (falls back to text if absent).
        report_data: Dict with keys:
            analysis_type, analyzed_name, analyzed_path,
            counters, rows, graph (optional).

    Returns:
        None
    """
    pdf = canvas.Canvas(pdf_path, pagesize=A4)
    width, height = A4

    draw_pdf_header(pdf, width, height, logo_path)

    y = height - CONTENT_TOP_FIRST_PAGE

    y = _render_analysis_info(pdf, y, report_data)
    y = _render_summary(pdf, y, report_data.get("counters", {}))
    y = _render_table_section(
        pdf, width, height, y, report_data.get("rows", []), logo_path
    )

    graph = report_data.get("graph")
    if graph is not None:
        y = _render_graph_section(pdf, width, height, y, graph, logo_path)

    draw_pdf_footer(pdf, width)
    pdf.save()
