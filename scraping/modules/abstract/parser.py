from abc import ABC, abstractmethod


class HtmlElement(ABC):

    @abstractmethod
    def text(self) -> str:
        pass

    @abstractmethod
    def attr(self, name: str) -> str | None:
        pass

    @abstractmethod
    def select(self, css: str) -> list["HtmlElement"]:
        pass

    @abstractmethod
    def select_one(self, css: str) -> "HtmlElement | None":
        pass

    @abstractmethod
    def find(self, tag: str, attrs: dict | None = None) -> "HtmlElement | None":
        pass


class HtmlParser(ABC):

    @abstractmethod
    def parse(self, html: str) -> HtmlElement:
        pass


class QuoteParser(ABC):

    @abstractmethod
    def parse(self, document: HtmlElement, base_url: str) -> list[dict]:
        pass
