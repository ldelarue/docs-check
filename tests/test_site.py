from __future__ import annotations

from pathlib import Path

from docs_check import site


def test_local_links(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "index.md").write_text(
        "[ok](other.md)\n[bad](missing.md)\n", encoding="utf-8"
    )
    (docs / "other.md").write_text("# Other\n", encoding="utf-8")
    errors = site.check(tmp_path, docs)
    assert len(errors) == 1
    assert "missing.md" in errors[0]


def test_slugify_matches_zensical() -> None:
    assert site.slugify("ALREADY\\_EXIST: Mail present in folder") == (
        "already_exist-mail-present-in-folder"
    )
    assert site.slugify("Error 1062: duplicate Kurt entry") == (
        "error-1062-duplicate-kurt-entry"
    )
    assert site.slugify("Internal error on onServer") == "internal-error-on-onserver"


def test_anchor_links(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "page.md").write_text(
        "---\ntitle: Page\n---\n\n# Page\n\n## Steps\n\n### ALREADY_EXIST: Mail present\n",
        encoding="utf-8",
    )
    (docs / "index.md").write_text(
        "# Index\n\n"
        "[ok](page.md#steps)\n"
        "[ok case](page.md#already_exist-mail-present)\n"
        "[ok same page](#index)\n"
        "[bad](page.md#nope)\n"
        "[bad same page](#nope)\n",
        encoding="utf-8",
    )
    errors = site.check(tmp_path, docs)
    assert len(errors) == 2
    assert all("broken anchor" in error for error in errors)
    assert any("#nope" in error and "page.md" in error for error in errors)
    assert any(error.endswith(": broken anchor -> #nope") for error in errors)
