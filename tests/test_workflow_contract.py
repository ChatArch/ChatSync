from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_publish_workflow_is_tag_only_and_main_guarded():
    workflow = (ROOT / ".github" / "workflows" / "publish.yml").read_text(encoding="utf-8")

    assert "on:\n  push:" in workflow
    assert "workflow" + "_dispatch:" not in workflow
    assert "id-token: write" in workflow
    assert "pypa/gh-action-pypi-publish@release/v1" in workflow
    assert "Verify tag matches package version" in workflow
    assert "Verify tag commit is on default branch" in workflow
    assert "git fetch --no-tags origin" in workflow
    assert "merge-base --is-ancestor" in workflow
    assert ("git fetch origin main " + "--tags") not in workflow
    assert ("git fetch origin master " + "--tags") not in workflow
    assert ("PYPI" + "_API" + "_TOKEN") not in workflow
    assert ("TWINE" + "_PASSWORD") not in workflow
    assert ("secrets" + ".PYPI") not in workflow
    assert ("environment" + ": pypi") not in workflow


def test_preview_workflow_derives_public_url_from_mkdocs_site_url():
    workflow = (ROOT / ".github" / "workflows" / "preview.yaml").read_text(encoding="utf-8")

    assert "git fetch origin gh-pages --depth=1 || true" in workflow
    assert "mike deploy dev --push --update-aliases --allow-empty" in workflow
    assert 'Path("mkdocs.yml")' in workflow
    assert "CHATARCH_PREVIEW_URL" in workflow
    assert "process.env.CHATARCH_PREVIEW_URL" in workflow
    assert "https://arch.gh.wzhecnu.cn/${" + "repo}/dev/" not in workflow
