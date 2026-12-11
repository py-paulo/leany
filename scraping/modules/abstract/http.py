from abc import ABC, abstractmethod


class HttpError(Exception):
    pass


class RequestTimeout(HttpError):
    pass


class Forbidden(HttpError):
    pass


class AuthenticationFailed(HttpError):
    def __init__(self, url: str):
        super().__init__(f"Authentication failed for {url}")
        self.url = url


class HttpResponse(ABC):

    @property
    @abstractmethod
    def text(self) -> str:
        pass

    @property
    @abstractmethod
    def status_code(self) -> int:
        pass


class HttpClient(ABC):
    @abstractmethod
    def get(self, url: str) -> HttpResponse:
        pass
    @abstractmethod
    def post(self, url: str, data: dict) -> HttpResponse:
        pass

