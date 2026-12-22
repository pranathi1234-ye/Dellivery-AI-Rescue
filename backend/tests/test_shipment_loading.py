import threading
import time
import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException

from app import main
from app.services.tms_client import TMSClient


class ShipmentReadTests(unittest.TestCase):
    def setUp(self):
        with main._ndr_lock:
            main._ndr_cache.clear()

    def test_clients_share_rate_limiter(self):
        self.assertIs(TMSClient(api_key="test").limiter, TMSClient(api_key="test").limiter)

    @patch("app.main.TMSClient")
    def test_successful_response_is_cached(self, client_type):
        client_type.return_value.list_ndr.return_value = [{"awb": "A1"}]
        self.assertEqual(main.get_ndr(), {"items": [{"awb": "A1"}]})
        self.assertEqual(main.get_ndr(), {"items": [{"awb": "A1"}]})
        client_type.return_value.list_ndr.assert_called_once_with(status="open")

    @patch("app.main.TMSClient")
    def test_cache_expires_after_twenty_seconds(self, client_type):
        client_type.return_value.list_ndr.side_effect = [[{"awb": "A1"}], [{"awb": "A2"}]]
        with patch("app.main.time.monotonic", side_effect=[100.0, 119.9, 120.0]):
            self.assertEqual(main.get_ndr()["items"][0]["awb"], "A1")
            self.assertEqual(main.get_ndr()["items"][0]["awb"], "A1")
            self.assertEqual(main.get_ndr()["items"][0]["awb"], "A2")
        self.assertEqual(client_type.return_value.list_ndr.call_count, 2)

    @patch("app.main.TMSClient")
    def test_concurrent_requests_share_one_refresh(self, client_type):
        barrier = threading.Barrier(5)
        def fetch(status):
            barrier.wait()
            return main.get_ndr(status)
        client_type.return_value.list_ndr.side_effect = lambda status: (time.sleep(.05), [{"awb": status}])[1]
        results = []
        threads = [threading.Thread(target=lambda: results.append(fetch("open"))) for _ in range(5)]
        for thread in threads: thread.start()
        for thread in threads: thread.join()
        self.assertEqual(len(results), 5)
        client_type.return_value.list_ndr.assert_called_once()

    @patch("app.services.tms_client.time.sleep")
    def test_tms_429_retries_using_retry_after(self, sleep):
        first = Mock(status_code=429, text="limited", headers={"Retry-After": "3"}, content=b"limited")
        second = Mock(status_code=200, text="{}", headers={}, content=b'{"items":[]}')
        second.json.return_value = {"items": []}
        client = TMSClient(base_url="https://example.invalid", api_key="test")
        client.session.request = Mock(side_effect=[first, second])
        self.assertEqual(client.request("GET", "/v1/ndr", attempts=2), {"items": []})
        sleep.assert_called_once_with(3)

    @patch("app.main.TMSClient")
    def test_api_maps_tms_error_to_502(self, client_type):
        client_type.return_value.list_ndr.side_effect = RuntimeError("sandbox unavailable")
        with self.assertRaises(HTTPException) as raised:
            main.get_ndr()
        self.assertEqual(raised.exception.status_code, 502)
        self.assertIn("retry", raised.exception.detail.lower())


if __name__ == "__main__":
    unittest.main()
