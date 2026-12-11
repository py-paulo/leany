import unittest
from unittest.mock import patch

import requests

from modules.abstract.http import AuthenticationFailed, Forbidden, RequestTimeout
from modules.abstract.template import ScrapeWorkflow
from modules.http import RequestsHttpClient
from modules.parser import BeautifulSoupParser
from modules.strategy import QuotesLogin


class ScriptedLogin:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0
        self.authenticated = False
        self.logout_calls = 0

    def authenticate(self):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        self.authenticated = True

    def logout(self):
        if not self.authenticated:
            return
        self.logout_calls += 1
        self.authenticated = False


class Parser:
    def parse(self, document, base_url):
        return [document]


class Pagination:
    def next_url(self, document, base_url):
        return None


class MemoryStorage:
    def __init__(self, last_page_url=None):
        self.last_page_url = last_page_url
        self.checkpoints = []

    def save(self, quotes):
        return 0

    def execution(self):
        if self.last_page_url is None and not self.checkpoints:
            return None
        return {"executed_at": "stored", "last_page_url": self.last_page_url}

    def save_execution(self, last_page_url):
        self.checkpoints.append(last_page_url)
        self.last_page_url = last_page_url


class ScriptedWorkflow(ScrapeWorkflow):
    def __init__(self, results, login, pagination=None, **kwargs):
        super().__init__(
            "https://quotes.toscrape.com",
            login,
            Parser(),
            pagination or Pagination(),
            kwargs.pop("storage", MemoryStorage()),
            **kwargs,
        )
        self.results = list(results)
        self.fetch_calls = 0
        self.urls = []

    def fetch(self, url):
        self.urls.append(url)
        self.fetch_calls += 1
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


class ScrapeWorkflowRetryTest(unittest.TestCase):
    def test_timeout_waits_double_the_base_until_the_limit(self):
        workflow = ScriptedWorkflow(
            [RequestTimeout("page"), RequestTimeout("page"), RequestTimeout("page"), "quote"],
            ScriptedLogin([None]),
            timeout_retries=3,
            timeout_base_delay=1,
        )

        with patch("modules.abstract.template.time.sleep") as sleep:
            quotes = workflow.run()

        self.assertEqual(quotes, ["quote"])
        self.assertEqual(workflow.fetch_calls, 4)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1, 2, 4])

    def test_timeout_raises_after_the_retry_limit(self):
        login = ScriptedLogin([None])
        workflow = ScriptedWorkflow(
            [RequestTimeout("page"), RequestTimeout("page"), RequestTimeout("page")],
            login,
            timeout_retries=2,
            timeout_base_delay=0.5,
        )

        with patch("modules.abstract.template.time.sleep") as sleep:
            with self.assertRaises(RequestTimeout):
                workflow.run()

        self.assertEqual(workflow.fetch_calls, 3)
        self.assertEqual(login.logout_calls, 1)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [0.5, 1])

    def test_forbidden_authenticates_again_and_loads_the_page(self):
        login = ScriptedLogin([None, None])
        workflow = ScriptedWorkflow(
            [Forbidden("page"), "quote"],
            login,
        )

        with patch("modules.abstract.template.time.sleep"):
            quotes = workflow.run()

        self.assertEqual(quotes, ["quote"])
        self.assertEqual(login.calls, 2)
        self.assertEqual(workflow.fetch_calls, 2)

    def test_forbidden_raises_when_authentication_fails(self):
        login = ScriptedLogin([
            None,
            RequestTimeout("login"),
            RequestTimeout("login"),
            RequestTimeout("login"),
            RequestTimeout("login"),
        ])
        workflow = ScriptedWorkflow(
            [Forbidden("page")],
            login,
            auth_retries=3,
            auth_interval=2,
        )

        with patch("modules.abstract.template.time.sleep") as sleep:
            with self.assertRaises(RequestTimeout):
                workflow.run()

        self.assertEqual(login.calls, 5)
        self.assertEqual(
            [call.args[0] for call in sleep.call_args_list],
            [2, 2, 2],
        )

    def test_authentication_retries_three_times_on_a_fixed_interval(self):
        login = ScriptedLogin([
            RequestTimeout("login"),
            RequestTimeout("login"),
            RequestTimeout("login"),
            None,
        ])
        workflow = ScriptedWorkflow(["quote"], login, auth_retries=3, auth_interval=2)

        with patch("modules.abstract.template.time.sleep") as sleep:
            quotes = workflow.run()

        self.assertEqual(quotes, ["quote"])
        self.assertEqual(login.calls, 4)
        self.assertEqual(login.logout_calls, 1)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [2, 2, 2])

    def test_rejected_login_fails_the_run_after_retries(self):
        progress = []
        login = ScriptedLogin([AuthenticationFailed("https://quotes.toscrape.com/login")] * 4)
        workflow = ScriptedWorkflow(
            [],
            login,
            auth_retries=3,
            auth_interval=2,
            on_progress=lambda **payload: progress.append(payload),
        )

        with patch("modules.abstract.template.time.sleep") as sleep:
            with self.assertRaises(AuthenticationFailed):
                workflow.run()

        self.assertEqual(login.calls, 4)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [2, 2, 2])
        self.assertEqual(progress[-1]["status"], "failed")
        self.assertIn("Authentication failed", progress[-1]["error"])
        self.assertEqual(login.logout_calls, 0)


class PageResponse:
    def __init__(self, text):
        self.text = text
        self.status_code = 200


class LoginHttp:
    def __init__(self, form, result):
        self.form = form
        self.result = result
        self.posted = None
        self.gets = []

    def get(self, url):
        self.gets.append(url)
        return PageResponse(self.form)

    def post(self, url, data):
        self.posted = data
        return PageResponse(self.result)


class QuotesLoginTest(unittest.TestCase):
    def test_login_succeeds_when_the_session_has_logout(self):
        http = LoginHttp(
            '<input name="csrf_token" value="token">',
            '<a href="/logout">Logout</a>',
        )
        QuotesLogin("https://quotes.toscrape.com/login", "user", "secret", http, BeautifulSoupParser()).authenticate()
        self.assertEqual(http.posted["csrf_token"], "token")
        self.assertEqual(http.posted["username"], "user")

    def test_login_fails_when_the_session_is_not_authenticated(self):
        http = LoginHttp(
            '<input name="csrf_token" value="token">',
            '<form action="/login"></form>',
        )
        login = QuotesLogin("https://quotes.toscrape.com/login", "", "secret", http, BeautifulSoupParser())
        with self.assertRaises(AuthenticationFailed):
            login.authenticate()
        login.logout()
        self.assertEqual(http.gets, ["https://quotes.toscrape.com/login"])

    def test_logout_requests_the_logout_path_after_authentication(self):
        http = LoginHttp(
            '<input name="csrf_token" value="token">',
            '<a href="/logout">Logout</a>',
        )
        login = QuotesLogin("https://quotes.toscrape.com/login", "user", "secret", http, BeautifulSoupParser())
        login.authenticate()
        login.logout()
        self.assertEqual(http.gets[-1], "https://quotes.toscrape.com/logout")
        login.logout()
        self.assertEqual(http.gets.count("https://quotes.toscrape.com/logout"), 1)


class MappedPagination:
    def __init__(self, pages):
        self.pages = pages

    def next_url(self, document, base_url):
        return self.pages[document]


class ScrapeWorkflowResumeTest(unittest.TestCase):
    def test_resumes_from_the_last_mapped_page_and_clears_it_at_the_end(self):
        page_two = "https://quotes.toscrape.com/page/2/"
        page_three = "https://quotes.toscrape.com/page/3/"
        storage = MemoryStorage(last_page_url=page_two)
        workflow = ScriptedWorkflow(
            ["page-2", "page-3"],
            ScriptedLogin([None]),
            pagination=MappedPagination({"page-2": page_three, "page-3": None}),
            storage=storage,
        )

        with patch("modules.abstract.template.time.sleep"):
            quotes = workflow.run()

        self.assertEqual(quotes, ["page-2", "page-3"])
        self.assertEqual(workflow.urls, [page_two, page_three])
        self.assertEqual(storage.checkpoints, [page_two, None])
        self.assertIsNone(storage.execution()["last_page_url"])


class FakeResponse:
    def __init__(self, status_code, text="ok"):
        self.status_code = status_code
        self.text = text


class FakeSession:
    def __init__(self, get_result):
        self.get_result = get_result
        self.timeout = None

    def get(self, url, timeout=None, **kwargs):
        self.timeout = timeout
        if isinstance(self.get_result, Exception):
            raise self.get_result
        return self.get_result

    def post(self, url, timeout=None, **kwargs):
        return FakeResponse(200)


class RequestsHttpClientTest(unittest.TestCase):
    def test_timeout_becomes_request_timeout(self):
        session = FakeSession(requests.Timeout("slow"))
        client = RequestsHttpClient(session=session, timeout=10)

        with self.assertRaises(RequestTimeout):
            client.get("https://quotes.toscrape.com")

        self.assertEqual(session.timeout, 10)

    def test_interval_zero_skips_wait_and_log(self):
        session = FakeSession(FakeResponse(200))
        client = RequestsHttpClient(session=session, timeout=10, request_interval=0)

        with patch("modules.http.time.sleep") as sleep, patch("modules.http.logger.info") as info:
            client.get("https://quotes.toscrape.com/login")
            client.post("https://quotes.toscrape.com/login", data={})
            client.get("https://quotes.toscrape.com/")

        sleep.assert_not_called()
        info.assert_not_called()

    def test_sleeps_between_requests(self):
        session = FakeSession(FakeResponse(200))
        client = RequestsHttpClient(session=session, timeout=10, request_interval=0.5)

        with patch("modules.http.time.sleep") as sleep:
            client.get("https://quotes.toscrape.com/login")
            client.post("https://quotes.toscrape.com/login", data={})
            client.get("https://quotes.toscrape.com/")

        self.assertEqual([call.args[0] for call in sleep.call_args_list], [0.5, 0.5])

    def test_forbidden_status_becomes_forbidden(self):
        session = FakeSession(FakeResponse(403))
        client = RequestsHttpClient(session=session, timeout=10)

        with self.assertRaises(Forbidden):
            client.get("https://quotes.toscrape.com/page/2/")


if __name__ == "__main__":
    unittest.main()
