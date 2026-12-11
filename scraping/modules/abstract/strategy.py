from abc import ABC, abstractmethod

from modules.abstract.parser import HtmlElement


class LoginStrategy(ABC):

    @abstractmethod
    def authenticate(self) -> None:
        pass

    def logout(self) -> None:
        return


class PaginationStrategy(ABC):
    @abstractmethod
    def next_url(self, document: HtmlElement, base_url: str) -> str | None:
        pass
