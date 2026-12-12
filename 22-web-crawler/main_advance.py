"""
================================================================================
COMPLETE BEAUTIFULSOUP4 MASTERCLASS & FASTAPI SCRAPER (main.py)
================================================================================
Run all standalone BeautifulSoup lessons in CMD / Terminal:
    python main.py

Run the FastAPI Scraper server in CMD / Terminal:
    uvicorn main:app --reload
    Then visit: http://127.0.0.1:8000/docs
================================================================================
"""

# pyright: reportOptionalMemberAccess=false, reportOptionalSubscript=false, reportAttributeAccessIssue=false, reportArgumentType=false
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Comment, NavigableString, Tag  # pyright: ignore[reportPrivateImportUsage]
from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel

app = FastAPI(title="BeautifulSoup4 Masterclass & Scraper API", version="1.0.0")


# ==============================================================================
# SAMPLE HTML DOCUMENT (Used for Offline, Deterministic Step-by-Step Lessons)
# ==============================================================================
SAMPLE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>TechDaily News & Store</title>
</head>
<body>
    <!-- Navigation Header -->
    <header id="main-header" class="site-header sticky">
        <h1 class="brand-title">TechDaily Portal</h1>
        <nav class="top-nav">
            <a href="/home" class="nav-link active" data-section="home">Home</a>
            <a href="/world" class="nav-link" data-section="world">World</a>
            <a href="https://partner.example.com/deals" class="nav-link external" target="_blank">Partner Deals</a>
        </nav>
    </header>

    <main id="content">
        <!-- Section 1: News Articles -->
        <section class="news-feed" data-category="top-stories">
            <h2>Top Headlines</h2>

            <article class="news-card featured" data-article-id="101">
                <span class="badge">Breaking</span>
                <h3><a href="/news/ai-breakthrough-2026" class="headline-link">Next-Gen AI Model Cuts Energy Use by 70%</a></h3>
                <p class="summary">Researchers unveiled an efficient architecture   with   extra   whitespace.</p>
                <div class="meta">
                    <span class="author">By Ananya Sharma</span>
                    <time datetime="2026-12-12">Dec 12, 2026</time>
                </div>
            </article>

            <article class="news-card" data-article-id="102">
                <h3><a href="/news/quantum-chip" class="headline-link">Quantum Processor Reaches 1,000 Logical Qubits</a></h3>
                <p class="summary">Error-corrected quantum computing moves closer to commercial reality.</p>
                <div class="meta">
                    <span class="author">By Rohan Verma</span>
                    <time datetime="2026-12-11">Dec 11, 2026</time>
                </div>
            </article>

            <article class="news-card sponsored" data-article-id="103">
                <h3><a href="/promo/cloud-credits" class="headline-link">Sponsored: Free Cloud Credits for Startups</a></h3>
                <p class="summary">Deploy FastAPI apps globally in seconds.</p>
                <div class="meta">
                    <span class="author">By Sponsor Team</span>
                </div>
            </article>
        </section>

        <!-- Section 2: Pricing / Inventory HTML Table -->
        <section class="pricing-section">
            <h2>Hardware Benchmarks & Pricing</h2>
            <table id="hardware-table" border="1">
                <thead>
                    <tr>
                        <th>Component</th>
                        <th>Category</th>
                        <th>Price (INR)</th>
                        <th>Stock</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>RTX 5090 Workstation</td>
                        <td>GPU</td>
                        <td data-raw-price="185000">₹1,85,000</td>
                        <td>In Stock</td>
                    </tr>
                    <tr>
                        <td>Ryzen 9 9950X</td>
                        <td>CPU</td>
                        <td data-raw-price="58000">₹58,000</td>
                        <td>Low Stock</td>
                    </tr>
                    <tr>
                        <td>DDR5 64GB Kit</td>
                        <td>RAM</td>
                        <td data-raw-price="21500">₹21,500</td>
                        <td>Out of Stock</td>
                    </tr>
                </tbody>
            </table>
        </section>
    </main>

    <footer id="site-footer">
        <p>Contact: <a href="mailto:editor@techdaily.example.com">editor@techdaily.example.com</a></p>
        <p class="copyright">© 2026 TechDaily Media</p>
    </footer>
</body>
</html>
"""


def section_banner(title: str) -> None:
    print(f"\n{'=' * 75}")
    print(f" {title}")
    print(f"{'=' * 75}")


# ==============================================================================
# LESSON 1: CREATING SOUP, PARSERS & BASIC TAG ACCESS
# ==============================================================================
def lesson_1_basics_and_parsers() -> None:
    section_banner("LESSON 1: Creating Soup, Parsers & Basic Tag Access")

    # Parsers available in BeautifulSoup:
    # 1. "html.parser" -> Built into Python (zero extra dependencies, fast enough for most tasks)
    # 2. "lxml"        -> Fastest C-based parser, very forgiving with broken HTML (`pip install lxml`)
    # 3. "html5lib"    -> Parses exactly like a web browser (`pip install html5lib`)
    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")

    # Direct dot-navigation gives you the FIRST matching tag
    print("Title tag:      ", soup.title)
    print("Title tag name: ", soup.title.name)
    print("Title text:     ", soup.title.text)
    print("First <h1>:     ", soup.h1.get_text(strip=True))
    print("First <a> href: ", soup.a["href"])  # Dictionary-style attribute access


# ==============================================================================
# LESSON 2: `.text` vs `.string` vs `.get_text()` vs `.stripped_strings`
# ==============================================================================
def lesson_2_extracting_text_cleanly() -> None:
    section_banner("LESSON 2: Extracting & Cleaning Text (.text vs .get_text)")

    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    summary_p = soup.find("p", class_="summary")

    # Notice SAMPLE_HTML has extra spaces: "architecture   with   extra   whitespace."
    print("Raw .text:                 ", repr(summary_p.text))
    print("get_text(strip=True):      ", repr(summary_p.get_text(strip=True)))

    # Normalize internal multi-spaces using `" ".join(text.split())`
    normalized = " ".join(summary_p.get_text().split())
    print("Normalized single spaces:  ", repr(normalized))

    # `.string` only works if a tag has ONE NavigableString child and NO nested tags!
    article = soup.find("article", class_="news-card")
    print("article.string (has nested tags -> None):", article.string)
    print(
        "article.get_text(' | ', strip=True):     ", article.get_text(" | ", strip=True)
    )

    # `.stripped_strings` yields every non-empty string inside an element
    meta_div = article.find("div", class_="meta")
    print("Meta stripped_strings list:", list(meta_div.stripped_strings))


# ==============================================================================
# LESSON 3: `find()` AND `find_all()` IN DEPTH (Classes, Dicts, Regex, Lambdas)
# ==============================================================================
def lesson_3_find_and_find_all() -> None:
    section_banner("LESSON 3: Mastering find() and find_all()")

    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")

    # 1. find() -> returns FIRST matching Tag (or None if not found)
    header = soup.find("header", id="main-header")
    print("Header classes (returned as a list):", header["class"])

    # 2. find_all() -> returns a ResultSet (list of Tags)
    all_articles = soup.find_all("article", class_="news-card")
    print(f"Total news cards found: {len(all_articles)}")

    # 3. `limit` parameter -> stop searching after N matches (faster on huge pages)
    first_two = soup.find_all("article", class_="news-card", limit=2)
    print(f"Limited to 2 cards:     {len(first_two)}")

    # 4. Passing a list of tag names
    headings = soup.find_all(["h1", "h2", "h3"])
    print("All h1/h2/h3 texts:", [h.get_text(strip=True) for h in headings])

    # 5. Filtering by custom `data-*` attributes using `attrs={...}`
    article_102 = soup.find("article", attrs={"data-article-id": "102"})
    print("Article 102 headline:", article_102.h3.get_text(strip=True))

    # 6. Filtering with Regular Expressions (`re.compile`)
    news_links = soup.find_all("a", href=re.compile(r"^/news/"))
    print("Regex `/news/` links:", [a["href"] for a in news_links])

    # 7. Filtering with a custom Python function (Lambda / Predicate)
    # Example: Find articles that have `data-article-id` AND are NOT sponsored
    non_sponsored = soup.find_all(
        lambda tag: (
            tag.name == "article"
            and tag.has_attr("data-article-id")
            and "sponsored" not in tag.get("class", [])  # type: ignore
        )
    )
    print("Non-sponsored count:", len(non_sponsored))


# ==============================================================================
# LESSON 4: CSS SELECTORS (`select()` & `select_one()`)
# ==============================================================================
def lesson_4_css_selectors() -> None:
    section_banner("LESSON 4: CSS Selectors with select() and select_one()")

    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")

    # `select_one()` returns the first match (like `find()`)
    first_headline = soup.select_one("section.news-feed article.featured h3 a")
    print("select_one featured:", first_headline.get_text(strip=True))

    # `select()` returns all matches as a list (like `find_all()`)
    # Descendant selector: `article.news-card .meta .author`
    authors = [
        el.get_text(strip=True) for el in soup.select("article.news-card .meta .author")
    ]
    print("All authors:        ", authors)

    # Attribute selectors: `[href^="https://"]` (starts with), `[data-article-id]`
    external_links = soup.select('nav.top-nav a[href^="https://"]')
    print("External nav links: ", [a["href"] for a in external_links])

    # `:not()` pseudo-class (supported by SoupSieve built into BS4!)
    organic_cards = soup.select("article.news-card:not(.sponsored)")
    print("Organic cards via :not(.sponsored):", len(organic_cards))


# ==============================================================================
# LESSON 5: ATTRIBUTES, RELATIVE URLS (`urljoin`), & SAFE EXTRACTION
# ==============================================================================
def lesson_5_attributes_and_urls() -> None:
    section_banner("LESSON 5: Safe Attribute Extraction & Resolving Relative URLs")

    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    base_url = "https://techdaily.example.com"

    for link in soup.select("a.headline-link"):
        # NEVER do `link["href"]` blindly in production—if `href` is missing, it raises KeyError!
        # Always use `.get("href")` safely:
        raw_href = link.get("href", "")
        full_url = urljoin(
            base_url, raw_href
        )  # Converts "/news/..." -> "https://techdaily.example.com/news/..."
        title = " ".join(link.get_text().split())
        print(f"  - {title} -> {full_url}")


# ==============================================================================
# LESSON 6: DOM TREE NAVIGATION (Parents, Children, Siblings)
# ==============================================================================
def lesson_6_dom_navigation() -> None:
    section_banner("LESSON 6: Navigating the DOM Tree (Parents, Children, Siblings)")

    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    featured_h3 = soup.select_one("article.featured h3")

    # Moving UP the tree
    parent_article = featured_h3.find_parent("article")
    print("Parent article ID:", parent_article.get("data-article-id"))

    # Moving SIDEWAYS (Siblings)
    next_summary = featured_h3.find_next_sibling("p")
    print("Next <p> sibling: ", " ".join(next_summary.get_text().split()))

    # Moving DOWN the tree (`.children` vs `.descendants`)
    nav = soup.find("nav", class_="top-nav")
    direct_a_children = [
        child.get_text(strip=True) for child in nav.find_all("a", recursive=False)
    ]
    print("Direct <a> children of <nav>:", direct_a_children)


# ==============================================================================
# LESSON 7: SCRAPING HTML TABLES INTO STRUCTURED PYTHON DICTS
# ==============================================================================
def lesson_7_scrape_html_table() -> None:
    section_banner("LESSON 7: Parsing HTML Tables into Python Dictionaries")

    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    table = soup.find("table", id="hardware-table")

    # Extract column headers from <thead>
    headers = [th.get_text(strip=True) for th in table.select("thead th")]

    records = []
    for row in table.select("tbody tr"):
        cells = row.find_all("td")
        row_data = {
            headers[0]: cells[0].get_text(strip=True),
            headers[1]: cells[1].get_text(strip=True),
            "display_price": cells[2].get_text(strip=True),
            # Extract clean numeric value from `data-raw-price` attribute!
            "numeric_price": int(cells[2]["data-raw-price"]),
            headers[3]: cells[3].get_text(strip=True),
        }
        records.append(row_data)

    for rec in records:
        print(" ", rec)


# ==============================================================================
# LESSON 8: MODIFYING HTML (`decompose`, `extract`, `new_tag`, `prettify`)
# ==============================================================================
def lesson_8_modifying_html() -> None:
    section_banner("LESSON 8: Cleaning & Modifying HTML (decompose, Comments, new_tag)")

    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")

    # 1. Remove HTML comments using `isinstance(..., Comment)`
    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()

    # 2. Completely destroy unwanted elements (e.g., sponsored cards, ads, <script>, <style>)
    for ad in soup.select("article.sponsored"):
        ad.decompose()

    # 3. Create and append a new tag dynamically
    footer = soup.find("footer", id="site-footer")
    new_p = soup.new_tag("p", attrs={"class": "scraped-note"})
    new_p.string = "Cleaned with BeautifulSoup4"
    footer.append(new_p)

    print(
        "Remaining articles after removing sponsored:",
        len(soup.select("article.news-card")),
    )
    print("Updated footer HTML:\n", footer.prettify())


# ==============================================================================
# LESSON 9: PRODUCTION FASTAPI SCRAPER ENDPOINTS (With Real-World Best Practices)
# ==============================================================================
class ArticleItem(BaseModel):
    title: str
    url: str
    author: str | None = None
    summary: str | None = None


class HardwareItem(BaseModel):
    component: str
    category: str
    display_price: str
    numeric_price: int
    stock: str


# Realistic browser headers prevent basic 403 Forbidden blocks from websites
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def parse_sample_articles(
    html: str, base_url: str, include_sponsored: bool = False
) -> list[ArticleItem]:
    """Reusable HTML parser function (easy to unit-test with pytest without network!)."""
    soup = BeautifulSoup(html, "html.parser")
    selector = (
        "article.news-card"
        if include_sponsored
        else "article.news-card:not(.sponsored)"
    )

    results: list[ArticleItem] = []
    for card in soup.select(selector):
        link_tag = card.select_one("h3 a.headline-link")
        if not link_tag:
            continue

        title = " ".join(link_tag.get_text().split())
        full_url = urljoin(base_url, link_tag.get("href", ""))

        author_tag = card.select_one(".author")
        author = (
            author_tag.get_text(strip=True).removeprefix("By ") if author_tag else None
        )

        summary_tag = card.select_one("p.summary")
        summary = " ".join(summary_tag.get_text().split()) if summary_tag else None

        results.append(
            ArticleItem(title=title, url=full_url, author=author, summary=summary)
        )

    return results


@app.get("/")
def home():
    return {
        "message": "BeautifulSoup4 + FastAPI Scraper API",
        "endpoints": [
            "/demo/articles",
            "/demo/hardware",
            "/scrape/indianexpress",
            "/scrape/links",
        ],
    }


@app.get("/demo/articles", response_model=list[ArticleItem])
def get_demo_articles(include_sponsored: bool = False):
    """Offline endpoint parsing SAMPLE_HTML—always works even without internet."""
    return parse_sample_articles(
        SAMPLE_HTML,
        base_url="https://techdaily.example.com",
        include_sponsored=include_sponsored,
    )


@app.get("/demo/hardware", response_model=list[HardwareItem])
def get_demo_hardware():
    """Offline endpoint demonstrating HTML table extraction."""
    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    items: list[HardwareItem] = []
    for row in soup.select("table#hardware-table tbody tr"):
        cols = row.find_all("td")
        items.append(
            HardwareItem(
                component=cols[0].get_text(strip=True),
                category=cols[1].get_text(strip=True),
                display_price=cols[2].get_text(strip=True),
                numeric_price=int(cols[2]["data-raw-price"]),
                stock=cols[3].get_text(strip=True),
            )
        )
    return items


@app.get("/scrape/indianexpress")
def scrape_indian_express(limit: int = Query(default=10, ge=1, le=50)):
    """
    Production-hardened version of your Indian Express scraper:
    - Sets a User-Agent header
    - Enforces a 10-second timeout so the server never hangs
    - Uses `response.raise_for_status()` and catches RequestException cleanly
    - Deduplicates headlines and resolves relative URLs with `urljoin`
    """
    url = "https://indianexpress.com/"
    try:
        response = requests.get(url, headers=DEFAULT_HEADERS, timeout=10)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to fetch target website: {exc}",
        )

    soup = BeautifulSoup(response.text, "html.parser")

    # Try your original class selector first, with fallback to general headline links
    anchors = soup.find_all("a", class_="topblockNews__sidebarLink")
    if not anchors:
        anchors = soup.select("h2 a, h3 a")

    seen_titles: set[str] = set()
    news: list[dict[str, str]] = []

    for item in anchors:
        clean_title = " ".join(item.get_text().split())
        href = item.get("href", "")
        if not clean_title or clean_title in seen_titles:
            continue

        seen_titles.add(clean_title)
        news.append(
            {
                "title": clean_title,
                "url": urljoin(url, href),
            }
        )
        if len(news) >= limit:
            break

    return {"source": url, "count": len(news), "news": news}


@app.get("/scrape/links")
def extract_links_from_url(
    url: str = Query(
        default="https://example.com",
        description="Full URL starting with http:// or https://",
    ),
    limit: int = Query(default=20, ge=1, le=100),
):
    """Generic link extractor endpoint demonstrating safe scraping of any webpage."""
    if not url.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=400, detail="URL must start with http:// or https://"
        )

    try:
        resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Request failed: {exc}")

    soup = BeautifulSoup(resp.text, "html.parser")
    links = []
    for a in soup.find_all("a", href=True):
        text = " ".join(a.get_text().split()) or "[No Text]"
        full_url = urljoin(url, a["href"])
        links.append({"text": text, "url": full_url})
        if len(links) >= limit:
            break

    return {
        "page_title": soup.title.get_text(strip=True) if soup.title else None,
        "links": links,
    }


# ==============================================================================
# RUN ALL 8 STANDALONE LESSONS WHEN EXECUTED DIRECTLY (`python main.py`)
# ==============================================================================
if __name__ == "__main__":
    lesson_1_basics_and_parsers()
    lesson_2_extracting_text_cleanly()
    lesson_3_find_and_find_all()
    lesson_4_css_selectors()
    lesson_5_attributes_and_urls()
    lesson_6_dom_navigation()
    lesson_7_scrape_html_table()
    lesson_8_modifying_html()
    print(
        "\nAll 8 BeautifulSoup lessons completed! Run `uvicorn main:app --reload` to test the API."
    )
