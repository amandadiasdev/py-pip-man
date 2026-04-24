"""
Constants used by the PDF report module.

Groups page geometry, layout tokens, and per-block column coordinates in a
single place so layout tweaks do not require hunting through report_pdf.py.
"""

from reportlab.lib.units import mm

# Page geometry 

PAGE_MARGIN = 18 * mm
CONTENT_TOP_FIRST_PAGE = 55 * mm  # distance from the top of page 1
CONTENT_TOP_NEW_PAGE = 45 * mm  # distance from the top of continuation pages

# Typography

FONT_REGULAR = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
FONT_ITALIC = "Helvetica-Oblique"

SIZE_TITLE = 16
SIZE_SECTION = 13
SIZE_BODY = 11
SIZE_TABLE = 10
SIZE_FOOTER = 9
SIZE_LOGO_FALLBACK = 18

# Layout tokens (vertical spacing, in mm) 

SPACE_AFTER_SECTION_TITLE = 8
SPACE_BETWEEN_BODY_LINES = 7
SPACE_BETWEEN_TABLE_ROWS = 6
SPACE_AFTER_HEADER_RULE = 4
SPACE_BELOW_HEADER_RULE = 6
SPACE_BETWEEN_BLOCKS = 10
SPACE_AFTER_SUMMARY = 6

# Page break thresholds 

MIN_Y_FOR_ROW = 30 * mm
MIN_Y_FOR_SECTION = 60 * mm
MIN_Y_FOR_GRAPH = 40 * mm

# Rule thicknesses 
RULE_HEADER = 0.8
RULE_FOOTER = 0.5
RULE_TABLE_HEADER = 0.4
RULE_BLOCK_SEPARATOR = 0.6

# Logo layout 

LOGO_X = 18 * mm
LOGO_WIDTH = 42 * mm
LOGO_HEIGHT = 16 * mm
LOGO_Y_FROM_TOP = 30 * mm
TITLE_Y_FROM_TOP = 20 * mm
HEADER_RULE_Y_FROM_TOP = 38 * mm

# Footer layout

FOOTER_RULE_Y = 18 * mm
FOOTER_TEXT_Y = 13 * mm

# Standard dependency block columns

STD_COL_NAME = 18 * mm
STD_COL_STATUS = 85 * mm
STD_COL_SIZE_END = 145 * mm
STD_COL_AGE_END = 175 * mm
STD_NAME_WRAP = 35

# Outdated dependency block columns 

OUT_COL_NAME = 18 * mm
OUT_COL_INSTALLED = 80 * mm
OUT_COL_LATEST = 110 * mm
OUT_COL_SIZE_END = 160 * mm
OUT_COL_AGE_END = 190 * mm
OUT_NAME_WRAP = 28

# Text
PATH_WRAP = 85
PLACEHOLDER = "---"
REPORT_TITLE = "Report"
FOOTER_LABEL = "PyPipMan - Dependency Report"
LOGO_FALLBACK_TEXT = "pypiman"
