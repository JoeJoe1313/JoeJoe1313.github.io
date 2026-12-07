"""Check built posts at phone, desktop, and wide widths, and save screenshots.

Serves the built site locally, opens each post in Chrome at each width, and reports
what is easy to miss by eye:

- the page scrolls sideways
- a code block scrolls sideways at desktop width or wider
- a word is split across lines inside a table cell
- a figure isn't centered in the column, or its caption is wider than its image

It saves a screenshot of every figure, table, and code block, and of the whole page,
so you can look at them. Needs Playwright and Google Chrome (or Playwright's own
Chromium). Run it outside the project environment:

    env -u VIRTUAL_ENV uv run --no-project --with playwright python -I \
        check_pages.py SITE_DIR SLUG [SLUG ...] --out SHOTS_DIR
"""

import argparse
import functools
import http.server
import threading
from pathlib import Path

WIDTHS = (500, 1300, 1920)

MEASURE = """() => {
  const content = document.querySelector('.article-content') || document.body;
  const column = content.getBoundingClientRect();
  const pres = [...content.querySelectorAll('pre')].map(
    p => [p.scrollWidth, p.clientWidth]);
  const figures = [...content.querySelectorAll('figure')].map(f => {
    const fig = f.getBoundingClientRect();
    const img = (f.querySelector('img, svg, iframe, pre') || f).getBoundingClientRect();
    const cap = (f.querySelector('figcaption') || f).getBoundingClientRect();
    const middle = (img.left + img.right) / 2;
    const columnMiddle = (column.left + column.right) / 2;
    return {offCenter: Math.abs(middle - columnMiddle),
            imgWidth: img.width, capWidth: cap.width, figWidth: fig.width};
  });
  const split = [];
  for (const cell of content.querySelectorAll('td, th')) {
    const walker = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const re = /\\S+/g;
      let m;
      while ((m = re.exec(node.data))) {
        if (/[-/]/.test(m[0])) continue;  // these may break at the hyphen or slash
        const range = document.createRange();
        range.setStart(node, m.index);
        range.setEnd(node, m.index + m[0].length);
        const tops = new Set([...range.getClientRects()]
          .filter(r => r.width > 0).map(r => Math.round(r.top)));
        if (tops.size > 1) split.push(m[0]);
      }
    }
  }
  return {pageWidth: document.documentElement.scrollWidth, pres, figures, split};
}"""


def problems(width: int, m: dict) -> list[str]:
    """The issues in one page's measurements, as readable lines."""
    found = []
    if m["pageWidth"] > width:
        found.append(f"page scrolls sideways ({m['pageWidth']}px wide)")
    if width >= 1300:
        for i, (scroll, client) in enumerate(m["pres"], start=1):
            if scroll > client:
                found.append(f"code block {i} is {scroll - client}px too wide")
    for i, f in enumerate(m["figures"], start=1):
        if f["offCenter"] > 2:
            found.append(f"figure {i} is {f['offCenter']:.0f}px off center")
        if f["capWidth"] > f["imgWidth"] + 2:
            found.append(f"figure {i}'s caption is wider than its image")
    if m["split"]:
        found.append(
            "words split in table cells: " + ", ".join(sorted(set(m["split"])))
        )
    return found


def launch(playwright):
    try:
        return playwright.chromium.launch(channel="chrome")
    except Exception:
        return playwright.chromium.launch()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("site", type=Path, help="the built site (OUTPUTDIR)")
    parser.add_argument("slugs", nargs="+", help="post slugs, without .html")
    parser.add_argument("--out", type=Path, required=True, help="screenshot folder")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    # Imported here, so that problems() can be tested without Playwright installed.
    from playwright.sync_api import sync_playwright

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    handler = functools.partial(Quiet, directory=str(args.site))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    total = 0
    with sync_playwright() as playwright:
        browser = launch(playwright)
        for slug in args.slugs:
            for width in WIDTHS:
                page = browser.new_page(viewport={"width": width, "height": 900})
                page.goto(f"{base}/{slug}.html", wait_until="networkidle")
                found = problems(width, page.evaluate(MEASURE))
                total += len(found)
                print(f"{slug} at {width}px: " + ("ok" if not found else ""))
                for line in found:
                    print(f"  - {line}")
                content = ".article-content"
                for kind in ("figure", "table", "pre"):
                    items = page.locator(f"{content} {kind}")
                    for i in range(items.count()):
                        shot = args.out / f"{slug}_{width}_{kind}{i + 1}.png"
                        items.nth(i).screenshot(path=str(shot))
                page.screenshot(
                    path=str(args.out / f"{slug}_{width}.png"), full_page=True
                )
                page.close()
        browser.close()
    server.shutdown()
    print(f"{total} problem(s). Screenshots in {args.out}")
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
