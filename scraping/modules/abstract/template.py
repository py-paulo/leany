import time
from abc import ABC, abstractmethod

from logger import logger
from modules.abstract.http import Forbidden, HttpError, RequestTimeout
from modules.abstract.parser import HtmlElement


class ScrapeWorkflow(ABC):

    def __init__(
        self,
        base_url,
        login,
        parser,
        pagination,
        storage,
        timeout_retries: int = 3,
        timeout_base_delay: float = 1,
        auth_retries: int = 3,
        auth_interval: float = 2,
        on_progress=None,
    ):
        self.base_url = base_url
        self.login = login
        self.parser = parser
        self.pagination = pagination
        self.storage = storage
        self.timeout_retries = timeout_retries
        self.timeout_base_delay = timeout_base_delay
        self.auth_retries = auth_retries
        self.auth_interval = auth_interval
        self.on_progress = on_progress
        self.pages_processed = 0
        self.records_found = 0
        self.records_stored = 0

    def run(self) -> list[dict]:
        try:
            self.authenticate()
            self._notify(status="running")
            quotes = []
            url = self._start_url()
            while url:
                document = self._load(url)
                extracted = self.extract(document)
                stored = self.storage.save(extracted) or 0
                quotes.extend(extracted)
                self.pages_processed += 1
                self.records_found += len(extracted)
                self.records_stored += stored
                next_url = self.next_page(document)
                self.storage.save_execution(None if next_url is None else url)
                self._notify(status="running")
                url = next_url
            self._notify(status="completed")
            return quotes
        except Exception as error:
            self._notify(status="failed", error=str(error))
            raise
        finally:
            self._logout()

    def _notify(self, **payload) -> None:
        if not self.on_progress:
            return
        self.on_progress(
            status=payload["status"],
            pages_processed=self.pages_processed,
            records_found=self.records_found,
            records_stored=self.records_stored,
            error=payload.get("error"),
        )

    def _start_url(self) -> str:
        state = self.storage.execution()
        last_page_url = state.get("last_page_url") if state else None
        if last_page_url:
            logger.info("Resuming from {}", last_page_url)
            return last_page_url
        return self.base_url

    def _load(self, url: str) -> HtmlElement:
        try:
            return self._fetch_retrying_timeout(url)
        except Forbidden:
            logger.warning("Access forbidden for {}; authenticating again", url)
            self.authenticate()
            return self._fetch_retrying_timeout(url)

    def _fetch_retrying_timeout(self, url: str) -> HtmlElement:
        for retry in range(self.timeout_retries + 1):
            try:
                return self.fetch(url)
            except RequestTimeout:
                if retry == self.timeout_retries:
                    logger.error("Timeout on {} after {} retries", url, retry)
                    raise
                delay = self.timeout_base_delay * (2 ** retry)
                logger.warning(
                    "Timeout on {}; retry {}/{} in {}s",
                    url,
                    retry + 1,
                    self.timeout_retries,
                    delay,
                )
                time.sleep(delay)

    def authenticate(self) -> None:
        for retry in range(self.auth_retries + 1):
            try:
                self.login.authenticate()
                return
            except HttpError:
                if retry == self.auth_retries:
                    logger.error("Authentication failed after {} retries", retry)
                    raise
                logger.warning(
                    "Authentication failed; retry {}/{} in {}s",
                    retry + 1,
                    self.auth_retries,
                    self.auth_interval,
                )
                time.sleep(self.auth_interval)

    def _logout(self) -> None:
        try:
            self.login.logout()
        except Exception as error:
            logger.warning("Logout failed: {}", error)

    @abstractmethod
    def fetch(self, url: str) -> HtmlElement:
        pass

    def extract(self, document: HtmlElement) -> list[dict]:
        return self.parser.parse(document, self.base_url)

    def next_page(self, document: HtmlElement) -> str | None:
        return self.pagination.next_url(document, self.base_url)
