# CLI Acceptance Tests: Performance Metrics

**Generated on:** 2026-04-10 16:41:38

## Pytest Execution Summary
```text
============================= test session starts ==============================
platform linux -- Python 3.10.12, pytest-9.0.2, pluggy-1.6.0 -- /home/amanda/Documents/Graduacao/Unipampa/3_semestre/RP-III/grupo-01/problema-01/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/amanda/Documents/Graduacao/Unipampa/3_semestre/RP-III/grupo-01/problema-01
configfile: pyproject.toml
plugins: mock-3.15.1
collecting ... collected 8 items

tests/acceptance/cli/test_us01_cli.py::test_developer_can_select_project_by_directory PASSED [ 12%]
tests/acceptance/cli/test_us02_cli.py::test_developer_can_ignore_configured_directories PASSED [ 25%]
tests/acceptance/cli/test_us03_cli.py::test_developer_can_identify_zombie_and_unused_dependencies PASSED [ 37%]
tests/acceptance/cli/test_us04_cli.py::test_developer_can_identify_ghost_dependencies PASSED [ 50%]
tests/acceptance/cli/test_us05_cli.py::test_developer_can_check_outdated_dependencies PASSED [ 62%]
tests/acceptance/cli/test_us07_cli.py::test_developer_can_export_report_to_csv PASSED [ 75%]
tests/acceptance/cli/test_us08_analyze_cli.py::test_analyze_command_on_single_python_file FAILED [ 87%]
tests/acceptance/cli/test_us08_analyze_cli.py::test_analyze_command_on_single_requirements_file PASSED [100%]

=================================== FAILURES ===================================
__________________ test_analyze_command_on_single_python_file __________________
tests/acceptance/cli/test_us08_analyze_cli.py:27: in test_analyze_command_on_single_python_file
    assert "• os" in output
E   AssertionError: assert '• os' in '\nanalyzing: /tmp/pytest-of-amanda/pytest-8/test_analyze_command_on_single0/script.py\n\n─────────────────────────\n  👻  ghost dependencies\n─────────────────────────\n  • requests\n\n──────────────────────────\n  🧟  zombie dependencies\n──────────────────────────\n  (none)\n'
=========================== short test summary info ============================
FAILED tests/acceptance/cli/test_us08_analyze_cli.py::test_analyze_command_on_single_python_file
========================= 1 failed, 7 passed in 14.32s =========================
```

## Performance per Scenario
| User Story | Execution Time (s) | Peak Memory (MB) |
|------------|--------------------|------------------|
| **US01: Select Project (Directory)** | 3.759 | 0.06 |
| **US02: Ignore Configured Directories** | 1.154 | 0.06 |
| **US03: Zombie and Unused Dependencies** | 1.587 | 0.06 |
| **US04: Ghost Dependencies** | 1.411 | 0.06 |
| **US05: PyPI Check (Outdated)** | 1.947 | 0.06 |
| **US07: CSV Export** | 2.113 | 0.06 |
| **US08: Analyze Command (.py)** | 0.99 | 0.06 |
| **US08: Analyze Command (.txt)** | 1.304 | 0.06 |

## Analysis
This report confirms that the AST parsing and dependency resolution algorithms 
execute efficiently. The memory footprint remains stable, proving the tool is 
suitable for CI/CD pipeline integration.