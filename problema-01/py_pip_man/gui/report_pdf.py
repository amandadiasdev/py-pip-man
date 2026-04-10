import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm


def draw_pdf_header(pdf, width, height, logo_path):
    """
    Draws the PDF report header.

    Includes:
    - Logo on the left (if it exists and is valid)
    - Report title on the right
    - Bottom separator line

    Parameters:
        pdf (canvas.Canvas): reportlab PDF object.
        width (float): Page width.
        height (float): Page height.
        logo_path (str): Path to the logo image.
    """
    logo_drawn = False

    x_logo = 18 * mm
    y_logo = height - 30 * mm
    logo_width = 42 * mm
    logo_height = 16 * mm

    if logo_path and os.path.exists(logo_path):
        try:
            pdf.drawImage(
                logo_path,
                x_logo,
                y_logo,
                width=logo_width,
                height=logo_height,
                preserveAspectRatio=True,
            )
            logo_drawn = True
        except OSError:
            logo_drawn = False

    if not logo_drawn:
        pdf.setFont("Helvetica-Bold", 18)
        pdf.drawString(18 * mm, height - 20 * mm, "pypiman")

    pdf.setFillColorRGB(0, 0, 0)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawRightString(width - 18 * mm, height - 20 * mm, "Report")

    pdf.setLineWidth(0.8)
    pdf.line(18 * mm, height - 38 * mm, width - 18 * mm, height - 38 * mm)


def draw_pdf_footer(pdf, width):
    """
    Draws the PDF report footer.

    Includes:
    - Generation date and time
    - Tool name
    - Top separator line

    Parameters:
        pdf (canvas.Canvas): PDF object.
        width (float): Page width.
    """
    generation_date = datetime.now().strftime("%Y-%m-%d at %H:%M:%S")

    pdf.setLineWidth(0.5)
    pdf.line(18 * mm, 18 * mm, width - 18 * mm, 18 * mm)

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(18 * mm, 13 * mm, f"Generated on: {generation_date}")
    pdf.drawRightString(width - 18 * mm, 13 * mm, "PyPipMan - Dependency Report")


def wrap_text(text, max_length):
    """
    Splits a long text into multiple lines based on a maximum length.

    Parameters:
        text (str): Text to be split.
        max_length (int): Maximum number of characters per line.

    Returns:
        list: List of strings representing the wrapped lines.
    """
    words = str(text).split()
    lines = []
    current_line = ""

    for word in words:
        candidate = word if not current_line else f"{current_line} {word}"
        if len(candidate) <= max_length:
            current_line = candidate
        else:
            if current_line:
                lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    return lines


def write_text_block(pdf, x, y, text, max_length=90, line_spacing=6):
    """
    Writes a text block to the PDF with automatic line wrapping.

    Parameters:
        pdf (canvas.Canvas): PDF object.
        x (float): Starting horizontal position.
        y (float): Starting vertical position.
        text (str): Text to write.
        max_length (int): Maximum characters per line.
        line_spacing (int): Spacing between lines (in mm).

    Returns:
        float: New vertical position (y) after writing the text.
    """
    lines = wrap_text(text, max_length)

    for line in lines:
        pdf.drawString(x, y, line)
        y -= line_spacing * mm

    return y


def start_new_table_page(pdf, width, height, logo_path):
    """
    Creates a new PDF page to continue the table.

    Redraws:
    - Page header
    - Table header

    Parameters:
        pdf (canvas.Canvas): PDF object.
        width (float): Page width.
        height (float): Page height.
        logo_path (str): Path to the logo.

    Returns:
        float: New initial vertical position for the table.
    """
    draw_pdf_footer(pdf, width)
    pdf.showPage()
    draw_pdf_header(pdf, width, height, logo_path)

    y = height - 45 * mm

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(18 * mm, y, "DEPENDENCY")
    pdf.drawString(90 * mm, y, "STATUS")
    pdf.drawString(120 * mm, y, "SIZE (KB)")
    pdf.drawString(150 * mm, y, "AGE (days)")
    y -= 4 * mm

    pdf.setLineWidth(0.4)
    pdf.line(18 * mm, y, width - 18 * mm, y)
    y -= 6 * mm

    pdf.setFont("Helvetica", 10)
    return y


def draw_pdf_table(pdf, width, height, y, rows, logo_path):
    """
    Draws the dependency table in the PDF.

    Each row contains:
    - Dependency name
    - Status (DECLARED, GHOST, etc.)

    Handles automatic pagination when content exceeds the page limit.

    Parameters:
        pdf (canvas.Canvas): PDF object.
        width (float): Page width.
        height (float): Page height.
        y (float): Initial vertical position.
        rows (list): List of dependencies.
        logo_path (str): Path to the logo.

    Returns:
        float: New vertical position after drawing the table.
    """
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(18 * mm, y, "Dependency Details")
    y -= 8 * mm

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(18 * mm, y, "DEPENDENCY")
    pdf.drawString(90 * mm, y, "STATUS")
    pdf.drawString(120 * mm, y, "SIZE (KB)")
    pdf.drawString(150 * mm, y, "AGE (days)")
    y -= 4 * mm

    pdf.setLineWidth(0.4)
    pdf.line(18 * mm, y, width - 18 * mm, y)
    y -= 6 * mm

    pdf.setFont("Helvetica", 10)

    for row in rows:
        name = str(row.get("name", "-"))
        status = str(row.get("status", "-")).upper()
        size_kb = float(row.get("size_kb", 0.0))
        age_days = int(row.get("age_days", 0))

        wrapped_name = wrap_text(name, 35)
        line_count = max(len(wrapped_name), 1)
        row_height = line_count * 6 * mm

        if y - row_height < 30 * mm:
            y = start_new_table_page(pdf, width, height, logo_path)

        y_row = y
        for part in wrapped_name:
            pdf.drawString(18 * mm, y_row, part)
            y_row -= 6 * mm

        pdf.drawString(90 * mm, y, status)
        pdf.drawRightString(145 * mm, y, f"{size_kb:.2f}")
        pdf.drawRightString(180 * mm, y, str(age_days))
        y -= row_height

    return y


def generate_pdf_report(pdf_path, logo_path, report_data):
    """
    Generates the complete PDF report based on analysis data.

    The report includes:
    - Header with logo
    - Analysis information (type, name, path)
    - Summary with dependency counters
    - Detailed dependency table
    - Graph information (if available)
    - Footer with generation date

    Parameters:
        pdf_path (str): Path where the PDF will be saved.
        logo_path (str): Path to the logo image.
        report_data (dict): Dictionary containing:
            - analysis_type (str)
            - analyzed_name (str)
            - analyzed_path (str)
            - counters (dict)
            - rows (list)
            - graph (optional)

    Returns:
        None
    """
    pdf = canvas.Canvas(pdf_path, pagesize=A4)
    width, height = A4

    draw_pdf_header(pdf, width, height, logo_path)

    y = height - 55 * mm

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(18 * mm, y, "Analysis Information")
    y -= 8 * mm

    pdf.setFont("Helvetica", 11)
    pdf.drawString(
        18 * mm, y, f"Analysis type: {report_data.get('analysis_type', '---')}"
    )
    y -= 7 * mm

    pdf.drawString(
        18 * mm,
        y,
        f"Project/File analyzed: {report_data.get('analyzed_name', '---')}",
    )
    y -= 7 * mm

    y = write_text_block(
        pdf,
        18 * mm,
        y,
        f"Analyzed path: {report_data.get('analyzed_path', '---')}",
        max_length=85,
        line_spacing=6,
    )

    y -= 4 * mm

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(18 * mm, y, "Summary")
    y -= 8 * mm

    pdf.setFont("Helvetica", 11)

    counters = report_data.get("counters", {})

    summary = [
        f"Total dependencies: {counters.get('all', 0)}",
        f"Declared: {counters.get('declared', 0)}",
        f"Ghost: {counters.get('ghost', 0)}",
        f"Zombie: {counters.get('zombie', 0)}",
        f"Missing: {counters.get('missing', 0)}",
        f"Unused: {counters.get('unused', 0)}",
    ]

    for line in summary:
        pdf.drawString(18 * mm, y, line)
        y -= 6 * mm

    y -= 6 * mm

    rows = report_data.get("rows", [])
    y = draw_pdf_table(pdf, width, height, y, rows, logo_path)

    graph = report_data.get("graph")
    if graph is not None:
        y -= 8 * mm

        if y < 40 * mm:
            draw_pdf_footer(pdf, width)
            pdf.showPage()
            draw_pdf_header(pdf, width, height, logo_path)
            y = height - 45 * mm

        pdf.setFont("Helvetica-Bold", 13)
        pdf.drawString(18 * mm, y, "Graph Information")
        y -= 8 * mm

        pdf.setFont("Helvetica", 11)

        try:
            nodes = graph.number_of_nodes()
            edges = graph.number_of_edges()
            pdf.drawString(18 * mm, y, f"Number of nodes: {nodes}")
            y -= 6 * mm
            pdf.drawString(18 * mm, y, f"Number of edges: {edges}")
        except AttributeError:
            pdf.drawString(18 * mm, y, "Graph information unavailable.")

    draw_pdf_footer(pdf, width)
    pdf.save()