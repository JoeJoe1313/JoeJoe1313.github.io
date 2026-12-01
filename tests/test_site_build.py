"""The strict build. It needs Stork, which CI installs only in the build job."""

import os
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
Tags: python
Slug: a-post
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


@pytest.fixture
def build_post(tmp_path):
    """Build a small site that has one post and the real pages and images."""

    def run(body="Some text.", date="2025-01-01 07:00"):
        content = tmp_path / "content"
        (content / "articles").mkdir(parents=True)
        (content / "tech-notes").mkdir()
        for name in ("code", "data", "images", "pages", "theme"):
            (content / name).symlink_to(ROOT / "content" / name)
        post = content / "articles" / "2025-01-01-a-post.md"
        post.write_text(POST.format(date=date, body=body), encoding="utf-8")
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


def test_invalid_date_fails_the_build(build_post):
    assert build_post(date="not-a-date").returncode != 0
