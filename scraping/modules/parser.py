from bs4 import BeautifulSoup

from modules.abstract.parser import HtmlElement, HtmlParser


class BeautifulSoupElement(HtmlElement):

    def __init__(self, node):
        self._node = node

    def text(self) -> str:
        return self._node.get_text(strip=True)

    def attr(self, name: str) -> str | None:
        return self._node.get(name)

    def select(self, css: str) -> list[HtmlElement]:
        return [BeautifulSoupElement(node) for node in self._node.select(css)]

    def select_one(self, css: str) -> HtmlElement | None:
        node = self._node.select_one(css)
        return BeautifulSoupElement(node) if node else None

    def find(self, tag: str, attrs: dict | None = None) -> HtmlElement | None:
        node = self._node.find(tag, attrs=attrs)
        return BeautifulSoupElement(node) if node else None


class BeautifulSoupParser(HtmlParser):

    def parse(self, html: str) -> HtmlElement:
        return BeautifulSoupElement(BeautifulSoup(html, "html.parser"))

