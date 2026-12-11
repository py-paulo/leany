import os
import sys

from index import build_workflow
from status_client import StatusClient, database_fallback


def main() -> None:
    execution_id = os.environ["EXECUTION_ID"]
    client = StatusClient(
        execution_id,
        os.environ.get("WEBSOCKET_URL", ""),
        fallback=database_fallback,
    )

    def on_progress(**payload):
        client.send(**payload)

    try:
        build_workflow(on_progress=on_progress).run()
    except Exception:
        sys.exit(1)
    finally:
        client.close()


if __name__ == "__main__":
    main()
