from abc import ABC, abstractmethod


class QuoteStorage(ABC):

    @abstractmethod
    def save(self, quotes: list[dict]) -> int:
        pass

    @abstractmethod
    def execution(self) -> dict | None:
        pass

    @abstractmethod
    def save_execution(self, last_page_url: str | None) -> None:
        pass
