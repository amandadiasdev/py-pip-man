"""
Visual constants and theme definitions for the pypipman GUI.

Two themes are available: "dark" (default) and "light". The active theme
is selected at import time via the PYPIPMAN_THEME environment variable.
All colour constants are exported as module-level names so that existing
imports across the GUI package require no changes.

Usage:
    PYPIPMAN_THEME=light uv run pypipman gui
"""

import os
import platform

_DARK = {
    "BG": "#08142B",
    "HDR_BG": "#091531",
    "CARD": "#0B1833",
    "PRI": "#4D59B1",
    "PRI2": "#CE73D7",
    "TAB_ON": "#314C9A",
    "T_TITLE": "#F4F7FF",
    "T_MAIN": "#D8DDF1",
    "T_MID": "#B0BCE0",
    "BORDER": "#2B3E68",
    "BLUE": "#57A7FF",
    "HDR_T_MID": "#B0BCE0",
}

_LIGHT = {
    "BG": "#F0F4FF",
    "HDR_BG": "#0F172B",
    "CARD": "#D7EBFF",
    "PRI": "#4D59B1",
    "PRI2": "#CE73D7",
    "TAB_ON": "#314C9A",
    "T_TITLE": "#0D1B3E",
    "T_MAIN": "#1E2D5A",
    "T_MID": "#3E5DF5",
    "BORDER": "#1E2D5A",
    "BLUE": "#2B6CB0",
    "HDR_T_MID": "#8BA6FF",
}

_theme_name = os.environ.get("PYPIPMAN_THEME", "dark").lower()
THEME = _LIGHT if _theme_name == "light" else _DARK

BG = THEME["BG"]
HDR_BG = THEME["HDR_BG"]
CARD = THEME["CARD"]
PRI = THEME["PRI"]
PRI2 = THEME["PRI2"]
TAB_ON = THEME["TAB_ON"]
T_TITLE = THEME["T_TITLE"]
T_MAIN = THEME["T_MAIN"]
T_MID = THEME["T_MID"]
HDR_T_MID = THEME["HDR_T_MID"]
BORDER = THEME["BORDER"]
BLUE = THEME["BLUE"]

BASE_DIR = os.path.dirname(__file__)
LOGO_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "logo.png"))

DEPENDENCY_TYPES = [
    ("declared_dependencies", "declared", "Declared"),
    ("ghost_dependencies", "ghost", "Ghost"),
    ("zombie_dependencies", "zombie", "Zombie"),
    ("missing_dependencies", "missing", "Missing"),
    ("unused_dependencies", "unused", "Unused"),
    ("outdated_dependencies", "outdated", "Outdated"),
]

if platform.system() == "Windows":
    FONT = "Segoe UI"
else:
    FONT = "Noto Sans"
