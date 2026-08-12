from pathlib import Path

from click.testing import CliRunner

from chatsync import __version__
from chatsync.cli import main


ROOT = Path(__file__).resolve().parents[1]


def test_version_option_reports_package_version():
    result = CliRunner().invoke(main, ["--version"])

    assert result.exit_code == 0
    assert f"chatsync, version {__version__}" in result.output


def test_help_mentions_tree_option():
    result = CliRunner().invoke(main, ["--help"])

    assert result.exit_code == 0
    assert "--tree" in result.output


def test_tree_is_generated_from_registered_click_surface():
    result = CliRunner().invoke(main, ["--tree"])

    assert result.exit_code == 0
    assert result.output == (
        "chatsync  # ChatArch synchronization tooling CLI.\n"
        "├── --version  # Print the current package version.\n"
        "├── --tree  # Print the registered CLI tree.\n"
        "└── --help  # Show CLI help and registered options.\n"
    )


def test_docs_cli_tree_matches_runtime_output():
    tree = CliRunner().invoke(main, ["--tree"]).output.strip()
    assert tree in (ROOT / "docs" / "cli-tree.md").read_text(encoding="utf-8")
    assert tree in (ROOT / "docs" / "cli-tree.en.md").read_text(encoding="utf-8")
