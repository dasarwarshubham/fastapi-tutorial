# BeautifulSoup4 (`bs4`) Masterclass & FastAPI Web Scraping Guide

This guide accompanies **`main.py`**, teaching you everything about parsing, navigating, searching, cleaning, and scraping HTML with **BeautifulSoup4** (`bs4`), plus how to expose scrapers cleanly inside **FastAPI**.

---

## 1. Installation & Running in CMD / Terminal

1. **Install required packages:**

   ```cmd
   pip install beautifulsoup4 requests "fastapi[standard]"
   ```

   _(Optional: install `lxml` for significantly faster C-based HTML parsing: `pip install lxml`)_

2. **Run all 8 interactive BeautifulSoup lessons in your terminal:**

   ```cmd
   python main.py
   ```

3. **Run the FastAPI Scraper server:**
   ```cmd
   uvicorn main:app --reload
   ```
   Open **`http://127.0.0.1:8000/docs`** in your browser to test the endpoints (`/demo/articles`, `/demo/hardware`, `/scrape/indianexpress`, and `/scrape/links`).

---

## 2. How BeautifulSoup Works (The 4 Core Object Types)

When you pass an HTML string into `soup = BeautifulSoup(html, "html.parser")`, BeautifulSoup converts the raw HTML text into a tree of four Python object types:

| Object Type           | What It Represents                                               | Example                                     |
| :-------------------- | :--------------------------------------------------------------- | :------------------------------------------ |
| **`BeautifulSoup`**   | The root document tree itself.                                   | `soup = BeautifulSoup(html, "html.parser")` |
| **`Tag`**             | An HTML element such as `<a>`, `<div>`, or `<table>`.            | `tag = soup.find("a")` (`tag.name == "a"`)  |
| **`NavigableString`** | The text content inside a tag.                                   | `tag.string`                                |
| **`Comment`**         | An HTML comment (`<!-- ... -->`), subclass of `NavigableString`. | `isinstance(node, Comment)`                 |

---

## 3. Choosing the Right HTML Parser

| Parser String       | Speed       | Forgiveness with Broken HTML | Installation                       |
| :------------------ | :---------- | :--------------------------- | :--------------------------------- |
| **`"html.parser"`** | Moderate    | Good                         | Built into Python standard library |
| **`"lxml"`**        | **Fastest** | Very High                    | `pip install lxml`                 |
| **`"html5lib"`**    | Slowest     | Exact browser behavior       | `pip install html5lib`             |

---

## 4. `find()` / `find_all()` vs. CSS Selectors (`select()` / `select_one()`)

BeautifulSoup gives you two equally powerful ways to locate elements:

### A. Pythonic Search Methods (`find` & `find_all`)

- **`soup.find(name, attrs, class_, string, ...)`**: Returns the **first** matching `Tag`, or `None` if nothing matches.
- **`soup.find_all(name, attrs, class_, limit, recursive, ...)`**: Returns a `ResultSet` (a Python `list`) of all matching `Tag`s.

```python
# Match by tag + CSS class (note the trailing underscore in `class_`)
soup.find_all("a", class_="topblockNews__sidebarLink")

# Match multiple tags at once
soup.find_all(["h1", "h2", "h3"])

# Match custom `data-*` attributes
soup.find("article", attrs={"data-article-id": "102"})

# Match with Regular Expressions
import re
soup.find_all("a", href=re.compile(r"^/news/"))

# Match with a custom Python predicate function
soup.find_all(lambda tag: tag.name == "article" and "sponsored" not in tag.get("class", []))
```

### B. CSS Selectors (`select` & `select_one`)

Powered under the hood by **SoupSieve**, supporting modern CSS selectors:

- **`soup.select_one("css selector")`**: Returns the **first** match (or `None`).
- **`soup.select("css selector")`**: Returns a **list** of all matches.

```python
# Nested descendant selector
soup.select("section.news-feed article.featured h3 a")

# Attribute starts-with selector
soup.select('a[href^="https://"]')

# Exclude elements with `:not()`
soup.select("article.news-card:not(.sponsored)")
```

---

## 5. Extracting Text & Attributes Safely

| Task                 | Recommended Approach                     | Why                                                                                                                     |
| :------------------- | :--------------------------------------- | :---------------------------------------------------------------------------------------------------------------------- |
| **Clean text**       | `" ".join(tag.get_text().split())`       | Strips leading/trailing whitespace AND collapses multiple internal spaces/newlines into single spaces.                  |
| **Safe attribute**   | `tag.get("href")`                        | Returns `None` instead of crashing with `KeyError` if an `<a>` tag lacks an `href`.                                     |
| **Multi-value attr** | `tag.get("class", [])`                   | Multi-valued attributes like `class="news-card featured"` are returned by BS4 as a `list`: `["news-card", "featured"]`. |
| **Relative URLs**    | `urljoin(base_url, tag.get("href", ""))` | Converts `/news/story` into `https://example.com/news/story` automatically.                                             |

---

## 6. Navigating the DOM Tree Relative to a Tag

Once you find an anchor element (like a heading or price cell), you can walk around it without re-searching the entire page:

- **Upwards:** `tag.parent`, `tag.parents`, `tag.find_parent("article")`
- **Downwards:** `tag.contents` (list), `tag.children` (iterator), `tag.descendants` (all nested nodes)
- **Sideways:** `tag.find_next_sibling()`, `tag.find_previous_sibling()`, `tag.find_next_siblings()`

---

## 7. Modifying & Cleaning HTML Before Parsing

When scraping messy articles, strip noise before extracting text:

- **`tag.decompose()`**: Completely removes a tag and its children from the tree and frees memory (ideal for `<script>`, `<style>`, ads, and cookie banners).
- **`tag.extract()`**: Removes a tag from the tree and returns it so you can inspect or move it elsewhere.
- **`soup.new_tag("p")`**: Creates a brand-new HTML element to insert with `.append()` or `.insert()`.

---

## 8. Production Web Scraping Checklist (Used in `main.py`)

When turning a script into a FastAPI endpoint like `/scrape/indianexpress`:

1. **Always pass a `User-Agent` header:** Many news sites block Python's default `python-requests/2.x` user agent with `403 Forbidden`.
2. **Always set `timeout=10`:** Without a timeout, a slow remote server will hang your FastAPI worker indefinitely.
3. **Check `response.raise_for_status()`:** Catch `requests.RequestException` and return a clean HTTP `502 Bad Gateway` instead of an unhandled `500 Internal Server Error`.
4. **Separate fetching from parsing:** Put your BeautifulSoup logic inside a pure helper function (`parse_sample_articles(html)`) so you can test it in `pytest` in milliseconds using saved HTML strings—zero internet required!
5. **Respect `robots.txt` & rate limits:** Avoid hammering target sites in tight loops; cache responses when serving multiple users.
