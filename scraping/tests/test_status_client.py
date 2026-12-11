import json
import unittest

from status_client import StatusClient


class BrokenConnection:
    def send(self, raw):
        raise ConnectionError(raw)

    def close(self):
        raise ConnectionError("already closed")


class StatusClientTest(unittest.TestCase):
    def test_sends_through_the_websocket_when_it_is_available(self):
        sent = []

        class Connection:
            def send(self, raw):
                sent.append(raw)

        client = StatusClient("abc", "ws://127.0.0.1:8765", connector=lambda url: Connection())
        client.send(status="running", pages_processed=1)

        message = json.loads(sent[0])
        self.assertEqual(message["execution_id"], "abc")
        self.assertEqual(message["pages_processed"], 1)

    def test_uses_the_database_when_the_websocket_is_unavailable(self):
        saved = []
        client = StatusClient(
            "abc",
            "ws://127.0.0.1:8765",
            connector=lambda url: (_ for _ in ()).throw(OSError("offline")),
            fallback=saved.append,
        )
        client.send(status="running")
        self.assertEqual(saved[0]["status"], "running")
        self.assertEqual(saved[0]["execution_id"], "abc")

    def test_falls_back_after_a_broken_connection(self):
        saved = []
        client = StatusClient("abc", "ws://127.0.0.1:8765", connector=lambda url: BrokenConnection(), fallback=saved.append)
        client.send(status="completed")
        self.assertEqual(saved[0]["status"], "completed")
        client.close()


if __name__ == "__main__":
    unittest.main()
