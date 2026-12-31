import contextlib
import io
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "rodokmen" / "tools"))
import ebadatelna


class RetryStatusTests(unittest.TestCase):
    def test_transient_http_error_reports_retry_and_returns_response(self):
        error = urllib.error.HTTPError("https://example.test", 503, "unavailable", {}, None)
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b"ok"
        response.geturl.return_value = "https://example.test"
        output = io.StringIO()

        with mock.patch.object(ebadatelna.time, "sleep"), \
                mock.patch.object(ebadatelna._op, "open", side_effect=[error, response]), \
                contextlib.redirect_stderr(output):
            body, url = ebadatelna.get("https://example.test")

        self.assertEqual((body, url), ("ok", "https://example.test"))
        self.assertIn("HTTP 503", output.getvalue())
        self.assertIn("další pokus za 2 s (2/4)", output.getvalue())

    def test_timeout_reports_retry(self):
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b"ok"
        response.geturl.return_value = "https://example.test"
        output = io.StringIO()

        with mock.patch.object(ebadatelna.time, "sleep"), \
                mock.patch.object(ebadatelna._op, "open", side_effect=[TimeoutError("timed out"), response]), \
                contextlib.redirect_stderr(output):
            body, _ = ebadatelna.get("https://example.test")

        self.assertEqual(body, "ok")
        self.assertIn("portál neodpovídá", output.getvalue())
        self.assertIn("další pokus za 2 s (2/4)", output.getvalue())

    def test_429_uses_retry_after(self):
        error = urllib.error.HTTPError("https://example.test", 429, "too many", {"Retry-After": "7"}, None)
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b"ok"
        response.geturl.return_value = "https://example.test"
        output = io.StringIO()

        with mock.patch.object(ebadatelna.time, "sleep"), \
                mock.patch.object(ebadatelna._op, "open", side_effect=[error, response]), \
                contextlib.redirect_stderr(output):
            body, _ = ebadatelna.get("https://example.test")

        self.assertEqual(body, "ok")
        self.assertIn("HTTP 429; další pokus za 7 s (2/4)", output.getvalue())

    def test_final_failure_raises_after_three_retry_messages(self):
        errors = [urllib.error.HTTPError("https://example.test", 503, "unavailable", {}, None) for _ in range(4)]
        output = io.StringIO()

        with mock.patch.object(ebadatelna.time, "sleep"), \
                mock.patch.object(ebadatelna._op, "open", side_effect=errors), \
                contextlib.redirect_stderr(output):
            with self.assertRaises(ebadatelna.Chyba) as ctx:
                ebadatelna.get("https://example.test")

        self.assertIn("HTTP 503", str(ctx.exception))
        self.assertEqual(output.getvalue().count("další pokus za"), 3)


if __name__ == "__main__":
    unittest.main()
