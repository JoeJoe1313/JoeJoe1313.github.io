"""The strict build. It needs Stork, which CI installs only in the build job."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.local_integration

ROOT = Path(__file__).parents[1]
POST = """---
Title: A Post
Date: {date}
Category: Python
Tags: {tags}
Slug: {slug}
Status: published
---

{body}
"""


def build(content, output):
    return subprocess.run(
        [sys.executable, "-m", "pelican", str(content), "-o", str(output)]
        + ["-s", str(ROOT / "pelicanconf.py"), "--fatal", "warnings"],
        cwd=ROOT,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=120,
    )


def make_content(tmp_path):
    """An empty content folder that has the real pages and images."""
    content = tmp_path / "content"
    for name in ("articles", "tech-notes", "study-notes", "math-notes"):
        (content / name).mkdir(parents=True)
    for name in ("code", "data", "images", "pages", "theme"):
        (content / name).symlink_to(ROOT / "content" / name)
    return content


def write_post(folder, slug, tags="python", body="Some text.", date="2025-01-01 07:00"):
    text = POST.format(date=date, tags=tags, slug=slug, body=body)
    (folder / f"2025-01-01-{slug}.md").write_text(text, encoding="utf-8")


def listed_posts(page):
    """The slugs that start with `in-` among the links of a page."""
    return set(re.findall(r'href="/(in-[a-z-]+)\.html"', page.read_text("utf-8")))


@pytest.fixture
def build_post(tmp_path):
    """Build a small site that has one post and the real pages and images."""

    def run(body="Some text.", date="2025-01-01 07:00"):
        content = make_content(tmp_path)
        write_post(content / "articles", "a-post", body=body, date=date)
        return build(content, tmp_path / "output")

    return run


def test_real_site_builds_without_warnings(tmp_path):
    result = build(ROOT / "content", tmp_path / "output")

    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "output" / "index.html").is_file()


def test_valid_post_builds(build_post, tmp_path):
    result = build_post()

    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "output" / "a-post.html").is_file()


@pytest.mark.parametrize(
    "body",
    [
        pytest.param('<img src="{static}/images/no.svg">', id="static image"),
        pytest.param("[a]({filename}/articles/no.md)", id="filename link"),
        pytest.param("{% include_code_collapsible no/no.py %}", id="included code"),
    ],
)
def test_missing_file_fails_the_build(build_post, body):
    assert build_post(body=body).returncode != 0


@pytest.mark.parametrize("kind", ["note", "warning"])
def test_note_becomes_a_box(build_post, tmp_path, kind):
    """Without the Markdown extension, the build passes and shows `!!!` as text."""
    result = build_post(body=f"First.\n\n!!! {kind}\n    Some text.")

    assert result.returncode == 0, result.stdout + result.stderr
    page = (tmp_path / "output" / "a-post.html").read_text("utf-8")
    assert f'<div class="admonition {kind}">' in page
    assert "!!!" not in page


def test_each_kind_of_post_is_listed_only_on_its_own_tab(tmp_path):
    content, output = make_content(tmp_path), tmp_path / "output"
    write_post(content / "articles", "in-articles")
    write_post(content / "tech-notes", "in-tech-notes", tags="python, tech-notes")
    write_post(content / "study-notes", "in-study-notes", tags="python, study-notes")
    write_post(content / "math-notes", "in-math-notes", tags="python, math-notes")

    result = build(content, output)

    assert result.returncode == 0, result.stdout + result.stderr
    assert listed_posts(output / "archives.html") == {"in-articles"}
    assert listed_posts(output / "tech-notes.html") == {"in-tech-notes"}
    assert listed_posts(output / "study-notes.html") == {"in-study-notes"}
    assert listed_posts(output / "math-notes.html") == {"in-math-notes"}
    assert listed_posts(output / "index.html") == {
        "in-articles",
        "in-tech-notes",
        "in-math-notes",
        "in-study-notes",
    }


def test_invalid_date_fails_the_build(build_post):
    assert build_post(date="not-a-date").returncode != 0
