import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from modules.abstract.template import ScrapeWorkflow
from modules.parser import BeautifulSoupParser
from modules.storage import SqliteQuoteStorage
from modules.strategy import QuotesPagination, QuotesParser
from tests.test_scrape_workflow import ScriptedLogin

BASE = "https://quotes.toscrape.com"

FIRST_PAGE = """
<div class="quote">
  <span class="text">“Keep going.”</span>
  <span>by <small class="author">Ada Lovelace</small>
  <a href="/author/Ada-Lovelace">(about)</a></span>
  <div class="tags">
    <a class="tag" href="/tag/life/page/1/">life</a>
    <a class="tag" href="/tag/work/page/1/">work</a>
  </div>
</div>
<li class="next"><a href="/page/2/">Next</a></li>
"""

LAST_PAGE = """
<div class="quote">
  <span class="text">“Keep going.”</span>
  <span>by <small class="author">Ada Lovelace</small>
  <a href="/author/Ada-Lovelace">(about)</a></span>
  <div class="tags">
    <a class="tag" href="/tag/life/page/1/">life</a>
    <a class="tag" href="/tag/work/page/1/">work</a>
  </div>
</div>
<div class="quote">
  <span class="text">“Arrive.”</span>
  <span>by <small class="author">Grace Hopper</small>
  <a href="/author/Grace-Hopper">(about)</a></span>
  <div class="tags">
    <a class="tag" href="/tag/code/page/1/">code</a>
  </div>
</div>
"""


class QuoteExtractionTest(unittest.TestCase):
    def test_maps_quote_text_author_and_tags(self):
        document = BeautifulSoupParser().parse(FIRST_PAGE)
        quotes = QuotesParser().parse(document, BASE)

        self.assertEqual(len(quotes), 1)
        self.assertEqual(quotes[0]["text"], "“Keep going.”")
        self.assertEqual(quotes[0]["author"]["name"], "Ada Lovelace")
        self.assertEqual(quotes[0]["author"]["url"], f"{BASE}/author/Ada-Lovelace")
        self.assertEqual(
            quotes[0]["tags"],
            [
                {"name": "life", "url": f"{BASE}/tag/life/page/1/"},
                {"name": "work", "url": f"{BASE}/tag/work/page/1/"},
            ],
        )


class QuotePaginationTest(unittest.TestCase):
    def test_follows_the_next_link_and_stops_on_the_last_page(self):
        parser = BeautifulSoupParser()
        pagination = QuotesPagination()

        self.assertEqual(
            pagination.next_url(parser.parse(FIRST_PAGE), BASE),
            f"{BASE}/page/2/",
        )
        self.assertIsNone(pagination.next_url(parser.parse(LAST_PAGE), BASE))


class HtmlWorkflow(ScrapeWorkflow):
    def __init__(self, pages, storage):
        super().__init__(
            BASE,
            ScriptedLogin([None]),
            QuotesParser(),
            QuotesPagination(),
            storage,
        )
        self._pages = list(pages)
        self._parser = BeautifulSoupParser()

    def fetch(self, url):
        return self._parser.parse(self._pages.pop(0))


class CollectionIntegrationTest(unittest.TestCase):
    def test_collects_pages_and_stores_each_quote_once(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quotes.db"
            storage = SqliteQuoteStorage(str(path))
            workflow = HtmlWorkflow([FIRST_PAGE, LAST_PAGE], storage)

            with patch("modules.abstract.template.time.sleep"):
                workflow.run()

            connection = sqlite3.connect(path)
            texts = [
                row[0]
                for row in connection.execute("SELECT json_extract(document, '$.text') FROM quotes ORDER BY 1")
            ]
            connection.close()

        self.assertEqual(texts, ["“Arrive.”", "“Keep going.”"])
        self.assertEqual(workflow.pages_processed, 2)
        self.assertEqual(workflow.records_found, 3)
        self.assertEqual(workflow.records_stored, 2)
