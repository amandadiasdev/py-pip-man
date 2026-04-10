import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from conftest import run_cli


def test_developer_can_identify_zombie_and_unused_dependencies(tmp_path: Path):
    """
    US03 - As a developer, I want the tool to cross-reference declared
    dependencies with imports found in the code, to identify dependencies
    that are declared but not used (unused) or imported but not used (zombies).
    """
    req_file = tmp_path / "requirements.txt"
    req_file.write_text("requests==2.33.1\nflask==3.0.0\n", encoding="utf-8")

    src_dir = tmp_path / "src"
    src_dir.mkdir()
    main_file = src_dir / "main.py"
    main_file.write_text(
        "import requests\n" "import numpy\n" "requests.get('https://example.com')\n",
        encoding="utf-8",
    )

    result = run_cli(["check", str(tmp_path)])
    output = result["stdout"].lower()

    assert result["returncode"] == 1
    assert "zombie dependencies" in output
    assert "• numpy" in output
    assert "unused dependencies" in output
    assert "• flask" in output
