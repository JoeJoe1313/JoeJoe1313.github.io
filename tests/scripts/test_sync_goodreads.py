import json
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

import pytest

from scripts.sync_goodreads import (
    BASE,
    QUOTES,
    SNAPSHOT,
    USER,
    book_preview,
    public_quotes,
    refresh,
    widget_books,
)

pytestmark = pytest.mark.unit

COVER = "https://i.gr-assets.com/images/books/123l/123456789._SX98_.jpg"
SIGN_IN_PAGE = "<title>Sign in</title>"


def widget(shelf):
    key = shelf.replace("-", "_")
    shelf_url = f"https://www.goodreads.com/review/list/{USER}?shelf={shelf}"
    markup = f"""
    <div class="gr_custom_container_{key}"><h2><a href="{shelf_url}">Books</a></h2>
    <div class="gr_custom_each_container_{key}">
    <div class="gr_custom_title_{key}">
    <a href="/review/show/42">Reader's Guide</a></div>
    <div class="gr_custom_author_{key}"><a>Test Author</a></div>
    <div class="gr_custom_book_container_{key}"><a><img src="{COVER}"></a></div>
    </div></div>"""
    literal = json.dumps(markup)[1:-1].replace("'", r"\'")
    return f"var widget_code = '{literal}';"


def quote_page(page, total):
    return f"""
    <title>Quotes - Joana Showing {page}-{page} of {total}</title>
    <div class="userQuoteContainer">
    <div class="quoteText">“Quote {page}”<br> ―
    <span class="authorOrTitle">A. Writer,</span>
    <script>unrelated widget</script></div>
    <a href="/quotes/{page}-sample">likes</a></div>"""


def description_page(text, controls=""):
    return (
        '<div data-testid="description">'
        f'<span class="Formatted">{text}</span>{controls}</div>'
    )


def test_widget_reads_new_book_cover_and_escaped_title():
    books = widget_books({"name": "favourite"}, lambda url: widget("favourite"))

    assert books[0]["title"] == "Reader's Guide"
    assert books[0]["id"] == "123456789"
    assert books[0]["cover_url"].startswith("https://i.gr-assets.com/")


@pytest.mark.parametrize(
    ("response", "error"),
    [
        pytest.param(widget("favourite"), "wrong shelf", id="another shelf"),
        pytest.param(SIGN_IN_PAGE, "unrecognized widget", id="sign-in page"),
    ],
)
def test_widget_rejects_wrong_response(response, error):
    with pytest.raises(ValueError, match=error):
        widget_books({"name": "currently-reading"}, lambda url: response)


def test_book_preview_follows_review_to_book_and_excludes_controls():
    body = " ".join(f"word{i}" for i in range(25))
    review = '<a class="bookTitle" href="/book/show/12345-a-book">A Book</a>'
    book = description_page(f"<b>{body}</b><br>More text.", "<button>More</button>")
    read = Mock(side_effect=[review, book])

    preview = book_preview(f"{BASE}/review/show/42", read)

    assert preview == (f"{BASE}/book/show/12345", body + "…")
    assert read.call_args.args == (f"{BASE}/book/show/12345",)


def test_book_link_in_widget_does_not_require_a_cover():
    script = (
        widget("favourite")
        .replace("/review/show/42", "/book/show/12345-a-book")
        .replace("123456789._SX98_.jpg", "placeholder.jpg")
    )

    (book,) = widget_books({"name": "favourite"}, lambda url: script)

    assert book["url"] == f"{BASE}/book/show/12345"


def test_quotes_are_read_from_every_page():
    read = Mock(side_effect=[quote_page(1, 2), quote_page(2, 2)])

    quotes = public_quotes(read)

    assert [quote["text"] for quote in quotes] == ["“Quote 1”", "“Quote 2”"]
    assert read.call_args.args == (QUOTES + "?page=2",)


def test_quotes_reject_a_repeated_page():
    with pytest.raises(ValueError, match="Duplicate quote"):
        public_quotes(lambda url: quote_page(1, 2))


def test_quotes_reject_a_sign_in_page():
    with pytest.raises(ValueError, match="Cannot confirm Goodreads quote list"):
        public_quotes(lambda url: SIGN_IN_PAGE)


class TestRefresh:
    @pytest.fixture
    def snapshot(self, tmp_path):
        path = tmp_path / "snapshot.json"
        path.write_bytes(SNAPSHOT.read_bytes())
        return path

    @pytest.fixture
    def book_page(self):
        """The book page is unavailable at first, and then has a description."""
        page = description_page("A short &amp; sweet summary.")
        return Mock(side_effect=[OSError("offline"), page])

    @pytest.fixture
    def read(self, book_page):
        def read(url):
            if url.startswith(QUOTES):
                return quote_page(1, 1)
            if url.startswith(f"{BASE}/book/show/"):
                return book_page(url)
            return widget(parse_qs(urlsplit(url).query)["shelf"][0])

        return read

    @staticmethod
    def first_books(path):
        shelves = json.loads(path.read_text(encoding="utf-8"))["shelves"]
        return [shelf["books"][0] for shelf in shelves]

    def test_shelf_failure_leaves_snapshot_untouched(self, snapshot, read):
        before = snapshot.read_bytes()
        last_shelf = json.loads(before)["shelves"][-1]["name"]

        def read_without_last_shelf(url):
            shelf = parse_qs(urlsplit(url).query).get("shelf")
            return SIGN_IN_PAGE if shelf == [last_shelf] else read(url)

        with pytest.raises(ValueError, match="unrecognized widget"):
            refresh(snapshot, read_without_last_shelf)

        assert snapshot.read_bytes() == before

    @pytest.mark.parametrize(
        "response",
        [
            pytest.param([""], id="empty bot challenge"),
            pytest.param([OSError("offline")], id="network error"),
            pytest.param([quote_page(1, 2), ""], id="second page missing"),
        ],
    )
    def test_quotes_failure_updates_shelves_and_keeps_saved_quotes(
        self, snapshot, read, response, capsys
    ):
        saved = json.loads(snapshot.read_text(encoding="utf-8"))["quotes"]
        quotes = Mock(side_effect=response)

        refresh(
            snapshot, lambda url: quotes(url) if url.startswith(QUOTES) else read(url)
        )

        assert json.loads(snapshot.read_text(encoding="utf-8"))["quotes"] == saved
        for book in self.first_books(snapshot):
            assert book["id"] == "123456789"
        assert "::warning::Could not refresh the quotes" in capsys.readouterr().out

    def test_missing_description_keeps_the_book_link(self, snapshot, read):
        before = snapshot.read_bytes()

        refresh(snapshot, read)

        assert snapshot.read_bytes() != before
        for book in self.first_books(snapshot):
            assert "description" not in book
            assert book["url"] == f"{BASE}/book/show/123456789"

    def test_next_refresh_adds_the_missing_description(self, snapshot, read):
        refresh(snapshot, read)
        refresh(snapshot, read)

        for book in self.first_books(snapshot):
            assert book["description"] == "A short & sweet summary."

    def test_refresh_without_changes_does_not_write(self, snapshot, read, book_page):
        refresh(snapshot, read)
        refresh(snapshot, read)
        before = snapshot.stat()

        refresh(snapshot, read)

        after = snapshot.stat()
        assert (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)
        assert book_page.call_count == 2
