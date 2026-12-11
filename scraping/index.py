from config import PASSWORD, REQUEST_INTERVAL, USERNAME, URL_BASE
from modules.http import RequestsHttpClient
from modules.parser import BeautifulSoupParser
from modules.storage import build_quote_storage
from modules.template import RequestsScrapeWorkflow
from modules.strategy import QuotesLogin, QuotesParser, QuotesPagination

def build_workflow(on_progress=None):
    base_url = URL_BASE
    http = RequestsHttpClient(timeout=10, request_interval=REQUEST_INTERVAL)
    documents = BeautifulSoupParser()
    return RequestsScrapeWorkflow(
        base_url=base_url,
        http=http,
        documents=documents,
        storage=build_quote_storage(),
        login=QuotesLogin(
            f"{base_url}/login",
            USERNAME,
            PASSWORD,
            http,
            documents,
        ),
        parser=QuotesParser(),
        pagination=QuotesPagination(),
        on_progress=on_progress,
    )


if __name__ == "__main__":
    build_workflow().run()