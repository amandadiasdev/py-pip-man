import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from conftest import run_cli


def test_developer_can_ignore_configured_directories(tmp_path: Path):
    """
    US02 - As a developer, I want the tool to ignore configured files and
    directories (e.g., tests/, docs/), to focus on analyzing the main code.
    """
    requirements_file = tmp_path / "requirements.txt"
    requirements_file.write_text("requests==2.33.1\n", encoding="utf-8")

    gitignore_file = tmp_path / ".gitignore"
    gitignore_file.write_text("tests/\n", encoding="utf-8")

    src_dir = tmp_path / "src"
    src_dir.mkdir()
    main_file = src_dir / "main.py"
    main_file.write_text(
        "import requests\n" "requests.get('https://example.com')\n", encoding="utf-8"
    )

    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    test_file = tests_dir / "test_main.py"
    test_file.write_text(
        "import pytest\n" "import boto3\n" "pytest.main()\n" "boto3.client('s3')\n",
        encoding="utf-8",
    )

    result = run_cli(["check", str(tmp_path)])
    output = result["stdout"].lower()

    assert result["returncode"] == 0
    assert "• requests" in output
    assert "• pytest" not in output
    assert "• boto3" not in output


def test_developer_can_ignore_multiple_directories_via_gitignore(tmp_path: Path):
    """Multiple entries in .gitignore are all respected."""
    (tmp_path / "requirements.txt").write_text("requests==2.33.1\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text("tests/\ndocs/\n", encoding="utf-8")

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "import requests\nrequests.get('https://example.com')\n", encoding="utf-8"
    )

    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_main.py").write_text(
        "import pytest\npytest.main()\n", encoding="utf-8"
    )

    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "build.py").write_text(
        "import sphinx\nsphinx.build()\n", encoding="utf-8"
    )

    result = run_cli(["check", str(tmp_path)])
    output = result["stdout"].lower()

    assert "• requests" in output
    assert "• pytest" not in output
    assert "• sphinx" not in output


def test_developer_can_ignore_nested_directory_via_gitignore(tmp_path: Path):
    """Nested paths in .gitignore (e.g., src/legacy/) are respected."""
    (tmp_path / "requirements.txt").write_text("requests==2.33.1\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text("src/legacy/\n", encoding="utf-8")

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "import requests\nrequests.get('https://example.com')\n", encoding="utf-8"
    )

    (tmp_path / "src" / "legacy").mkdir()
    (tmp_path / "src" / "legacy" / "old.py").write_text(
        "import deprecated_lib\ndeprecated_lib.run()\n", encoding="utf-8"
    )

    result = run_cli(["check", str(tmp_path)])
    output = result["stdout"].lower()

    assert "• requests" in output
    assert "• deprecated_lib" not in output


def test_developer_sees_ignored_imports_when_no_gitignore_exists(tmp_path: Path):
    """Negative control: without .gitignore, imports from tests/ leak into the report."""
    (tmp_path / "requirements.txt").write_text("requests==2.33.1\n", encoding="utf-8")

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "import requests\nrequests.get('https://example.com')\n", encoding="utf-8"
    )

    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_main.py").write_text(
        "import boto3\nboto3.client('s3')\n", encoding="utf-8"
    )

    result = run_cli(["check", str(tmp_path)])
    output = result["stdout"].lower()

    assert "• requests" in output
    assert "• boto3" in output
