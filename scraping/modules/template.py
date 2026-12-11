from config import AUTH_INTERVAL, AUTH_RETRIES, TIMEOUT_BASE_DELAY, TIMEOUT_RETRIES
from modules.abstract.template import ScrapeWorkflow
from modules.abstract.http import HttpClient
from modules.abstract.parser import HtmlElement, HtmlParser


class RequestsScrapeWorkflow(ScrapeWorkflow):

    def __init__(
        self,
        base_url,
        login,
        parser,
        pagination,
        storage,
        http: HttpClient,
        documents: HtmlParser,
        timeout_retries: int = TIMEOUT_RETRIES,
        timeout_base_delay: float = TIMEOUT_BASE_DELAY,
        auth_retries: int = AUTH_RETRIES,
        auth_interval: float = AUTH_INTERVAL,
        on_progress=None,
    ):
        super().__init__(
            base_url,
            login,
            parser,
            pagination,
            storage,
            timeout_retries=timeout_retries,
            timeout_base_delay=timeout_base_delay,
            auth_retries=auth_retries,
            auth_interval=auth_interval,
            on_progress=on_progress,
        )
        self.http = http
        self.documents = documents

    def fetch(self, url: str) -> HtmlElement:
        response = self.http.get(url)
        return self.documents.parse(response.text)
