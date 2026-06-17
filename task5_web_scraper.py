"""
PRODIGY INFOTECH INTERNSHIP - TASK 5
Web Scraping Program
Extracts product information (name, price, rating) from
books.toscrape.com — a legal, scraping-friendly practice site.
Saves data to a structured CSV file.
"""

import csv
import time
import urllib.request
import urllib.parse
from html.parser import HTMLParser
from datetime import datetime

BASE_URL = "https://books.toscrape.com/catalogue/"
OUTPUT_FILE = "products.csv"

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

# ── Minimal HTML Parser ───────────────────────────────────────────────────────

class BookParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.books = []
        self._current = {}
        self._in_title = False
        self._in_price = False
        self._in_article = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article" and "product_pod" in attrs.get("class", ""):
            self._current = {}
            self._in_article = True

        if self._in_article:
            # Rating from <p class="star-rating Three">
            if tag == "p" and "star-rating" in attrs.get("class", ""):
                cls = attrs.get("class", "").replace("star-rating", "").strip()
                self._current["rating"] = RATING_MAP.get(cls, 0)

            # Title from <h3><a title="Book Name">
            if tag == "a" and "title" in attrs:
                if "title" not in self._current:
                    self._current["title"] = attrs["title"]

            # Availability — <i class="icon-ok"> inside <p class="instock availability">
            if tag == "p" and "instock" in attrs.get("class", ""):
                self._current["availability"] = "In Stock"

    def handle_data(self, data):
        if self._in_article and data.strip().startswith("£"):
            if "price" not in self._current:
                self._current["price"] = data.strip()

    def handle_endtag(self, tag):
        if tag == "article" and self._in_article:
            if "title" in self._current and "price" in self._current:
                self._current.setdefault("availability", "Unknown")
                self.books.append(dict(self._current))
            self._in_article = False
            self._current = {}

class NextPageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.next_url = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "li" and attrs.get("class") == "next":
            self._in_next = True
        if hasattr(self, "_in_next") and self._in_next and tag == "a":
            self.next_url = attrs.get("href")
            self._in_next = False

# ── Fetching ──────────────────────────────────────────────────────────────────

def fetch_page(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.read().decode("utf-8", errors="replace")

def scrape_books(max_pages=5):
    all_books = []
    url = BASE_URL + "page-1.html"
    page = 1

    print(f"\n  🌐 Scraping books.toscrape.com (up to {max_pages} pages)...\n")

    while url and page <= max_pages:
        print(f"  📄 Page {page}: {url}")
        try:
            html = fetch_page(url)
        except Exception as e:
            print(f"  ❌ Failed to fetch page {page}: {e}")
            break

        # Parse books
        book_parser = BookParser()
        book_parser.feed(html)
        books = book_parser.books
        all_books.extend(books)
        print(f"     ✅ Found {len(books)} books (Total so far: {len(all_books)})")

        # Find next page
        next_parser = NextPageParser()
        next_parser.feed(html)
        if next_parser.next_url:
            url = BASE_URL + next_parser.next_url
        else:
            url = None
        page += 1
        time.sleep(0.5)  # polite delay

    return all_books

# ── CSV Export ────────────────────────────────────────────────────────────────

def save_to_csv(books, filename):
    fieldnames = ["#", "Title", "Price (£)", "Rating (★)", "Availability", "Scraped At"]
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for i, book in enumerate(books, 1):
            writer.writerow({
                "#": i,
                "Title": book.get("title", "N/A"),
                "Price (£)": book.get("price", "N/A").replace("£", ""),
                "Rating (★)": book.get("rating", "N/A"),
                "Availability": book.get("availability", "N/A"),
                "Scraped At": timestamp,
            })
    print(f"\n  💾 Data saved to: {filename}")

# ── Preview ───────────────────────────────────────────────────────────────────

def preview_books(books, n=5):
    print(f"\n  {'─'*65}")
    print(f"  {'#':<4} {'Title':<45} {'Price':>7} {'Rating':>6}")
    print(f"  {'─'*65}")
    for i, b in enumerate(books[:n], 1):
        title = b.get("title", "")[:43]
        price = b.get("price", "N/A")
        rating = "★" * b.get("rating", 0)
        print(f"  {i:<4} {title:<45} {price:>7} {rating:>6}")
    if len(books) > n:
        print(f"  ... and {len(books) - n} more books.")
    print(f"  {'─'*65}\n")

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("\n" + "="*44)
    print("   🕷️   WEB SCRAPER — BOOK PRODUCTS  🕷️")
    print("   Prodigy Infotech Internship - Task 5")
    print("   Source: books.toscrape.com")
    print("="*44)

    try:
        pages_input = input("\n  How many pages to scrape? (1-50, default 5): ").strip()
        max_pages = int(pages_input) if pages_input.isdigit() else 5
        max_pages = max(1, min(50, max_pages))
    except Exception:
        max_pages = 5

    books = scrape_books(max_pages=max_pages)

    if not books:
        print("\n  ❌ No books scraped. Check your internet connection.\n")
        return

    print(f"\n  🎉 Total books scraped: {len(books)}")
    preview_books(books, n=10)

    save_to_csv(books, OUTPUT_FILE)
    print(f"  ✅ Successfully saved {len(books)} books to '{OUTPUT_FILE}'\n")
    print("  Open the CSV in Excel/Google Sheets to explore the data!")
    print("  Columns: #, Title, Price (£), Rating (★), Availability, Scraped At\n")

if __name__ == "__main__":
    main()
