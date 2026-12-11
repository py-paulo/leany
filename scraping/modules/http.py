import time

import requests

from config import REQUEST_INTERVAL
from logger import logger
from modules.abstract.http import Forbidden, HttpResponse, HttpClient, RequestTimeout


class RequestsResponse(HttpResponse):

    def __init__(self, response: requests.Response):
        self._response = response

    @property
    def text(self) -> str:
        return self._response.text

    @property
    def status_code(self) -> int:
        return self._response.status_code


class RequestsHttpClient(HttpClient):

    def __init__(
        self,
        session: requests.Session | None = None,
        timeout: float = 10,
        request_interval: float = REQUEST_INTERVAL,
    ):
        self._session = session or requests.Session()
        self._timeout = timeout
        self._request_interval = request_interval
        self._requests_sent = 0

    def get(self, url: str) -> HttpResponse:
        return self._send(self._session.get, url)

    def post(self, url: str, data: dict) -> HttpResponse:
        return self._send(self._session.post, url, data=data)

    def _send(self, method, url: str, **kwargs) -> HttpResponse:
        self._wait_between_requests(url)
        try:
            response = method(url, timeout=self._timeout, **kwargs)
        except requests.Timeout as error:
            raise RequestTimeout(url) from error
        if response.status_code == 403:
            raise Forbidden(url)
        return RequestsResponse(response)

    def _wait_between_requests(self, url: str) -> None:
        should_wait = self._requests_sent > 0 and self._request_interval > 0
        self._requests_sent += 1
        if not should_wait:
            return
        logger.info("Waiting {}s before requesting {}", self._request_interval, url)
        time.sleep(self._request_interval)
