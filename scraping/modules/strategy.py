from urllib.parse import urljoin

from logger import logger
from modules.abstract.http import AuthenticationFailed, HttpClient
from modules.abstract.parser import HtmlElement, HtmlParser, QuoteParser
from modules.abstract.strategy import LoginStrategy, PaginationStrategy


class QuotesLogin(LoginStrategy):

    def __init__(self, login_url, username, password, http: HttpClient, documents: HtmlParser):
        self.login_url = login_url
        self.username = username
        self.password = password
        self.http = http
        self.documents = documents
        self._authenticated = False

    def authenticate(self) -> None:
        page = self.documents.parse(self.http.get(self.login_url).text)
        csrf = page.find("input", {"name": "csrf_token"})
        response = self.http.post(self.login_url, data={
            "csrf_token": csrf.attr("value") if csrf else None,
            "username": self.username,
            "password": self.password,
        })
        authenticated = self.documents.parse(response.text)
        if authenticated.select_one("a[href='/logout']") is None:
            raise AuthenticationFailed(self.login_url)
        self._authenticated = True

    def logout(self) -> None:
        if not self._authenticated:
            return
        logout_url = urljoin(self.login_url, "/logout")
        logger.info("Logging out {}", logout_url)
        self.http.get(logout_url)
        self._authenticated = False


class QuotesParser(QuoteParser):

    def parse(self, document: HtmlElement, base_url: str) -> list[dict]:
        quotes = []
        for block in document.select("div.quote"):
            about = block.select_one("a[href^='/author/']")
            quotes.append({
                "text": block.select_one("span.text").text(),
                "author": {
                    "name": block.select_one("small.author").text(),
                    "url": urljoin(base_url, about.attr("href")) if about else None,
                },
                "tags": [
                    {
                        "name": tag.text(),
                        "url": urljoin(base_url, tag.attr("href")),
                    }
                    for tag in block.select("div.tags a.tag")
                ],
            })
        return quotes

class QuotesPagination(PaginationStrategy):
    def next_url(self, document: HtmlElement, base_url: str) -> str | None:
        next_link = document.select_one("li.next a")
        href = next_link.attr("href") if next_link else None
        return urljoin(base_url, href) if href else None
