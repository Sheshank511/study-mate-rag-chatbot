import socket
import unittest
from unittest.mock import patch

from website import PageParser, WebsiteError, _public_addresses, load_website, load_websites


class WebsiteTests(unittest.TestCase):
    def test_extracts_main_content_and_title(self):
        parser = PageParser()
        parser.feed("""
            <head><title>Acme FAQ</title></head>
            <nav>Navigation</nav><main><h1>Refunds</h1>
            <p>Within <b>14 days</b>.</p><script>secret</script></main>
            <footer>Footer</footer>
        """)
        self.assertEqual(parser.extract(), ("Refunds\nWithin 14 days.", "Acme FAQ"))

    def test_final_url_preserved_after_redirect(self):
        with patch("website._request", side_effect=[
            ("https://example.com/docs", None, None),
            (None, "<main>Helpful documentation</main>", "text/html"),
        ]):
            doc = load_website("https://example.com")
        self.assertEqual(doc.metadata["source"], "https://example.com/docs")
        self.assertEqual(doc.page_content, "Helpful documentation")

    def test_private_addresses_rejected(self):
        for ip in ("127.0.0.1", "10.0.0.1", "169.254.169.254"):
            with self.subTest(ip=ip), patch("website.socket.getaddrinfo", return_value=[
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 80))
            ]):
                with self.assertRaises(WebsiteError):
                    _public_addresses("example.com", 80)

    def test_private_redirect_rejected(self):
        with patch("website.http.client.HTTPConnection") as connection, patch(
            "website.socket.getaddrinfo", side_effect=[
                [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 80))],
                [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 80))],
            ]
        ):
            response = connection.return_value.getresponse.return_value.__enter__.return_value
            response.status = 302
            response.getheader.return_value = "http://127.0.0.1/"
            with self.assertRaises(WebsiteError):
                load_website("http://example.com")
            self.assertEqual(connection.call_count, 1)

    def test_deduplicates_urls(self):
        with patch("website.load_website", side_effect=lambda url: url) as loader:
            self.assertEqual(load_websites(["https://example.com", "", " https://example.com "]), ["https://example.com"])
            self.assertEqual(loader.call_count, 1)

    def test_rejects_empty_content(self):
        with patch("website._request", return_value=(None, "<script>only JS</script>", "text/html")):
            with self.assertRaises(WebsiteError):
                load_website("https://example.com")


if __name__ == "__main__":
    unittest.main()
