import os
import platform

BG = "#08142B"
HDR_BG = "#091531"
CARD = "#0B1833"

PRI = "#4D59B1"
PRI2 = "#CE73D7"
TAB_ON = "#314C9A"

T_TITLE = "#F4F7FF"
T_MAIN = "#D8DDF1"
T_MID = "#B0BCE0"

BORDER = "#2B3E68"
BLUE = "#57A7FF"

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
