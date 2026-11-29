import http.client
import threading
import unittest
from urllib.parse import urlencode

from src.server import ShortenerHTTPServer


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server = ShortenerHTTPServer(("127.0.0.1", 0))
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.host, self.port = self.server.server_address

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection(self.host, self.port, timeout=3)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            return response.status, response.headers, response.read().decode("utf-8")
        finally:
            connection.close()

    def shorten(self, url, extra_headers=None):
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        headers.update(extra_headers or {})
        return self.request(
            "POST",
            "/shorten",
            urlencode({"url": url}),
            headers,
        )

    def test_home_displays_url_form_and_table_navigation(self):
        status, _, page = self.request("GET", "/")

        self.assertEqual(status, 200)
        self.assertIn('action="/shorten"', page)
        self.assertIn('name="url"', page)
        self.assertIn("줄이기", page)
        self.assertIn('href="/table"', page)

    def test_shorten_displays_clickable_link_and_redirects(self):
        url = "https://example.com/path?x=1&y=2"
        status, _, page = self.shorten(url)

        self.assertEqual(status, 200)
        self.assertIn("https://example.com/path?x=1&amp;y=2", page)
        self.assertIn(f'href="http://{self.host}:{self.port}/0"', page)

        status, headers, _ = self.request("GET", "/0")

        self.assertEqual(status, 302)
        self.assertEqual(headers.get("Location"), url)

    def test_invalid_url_returns_bad_request(self):
        status, _, page = self.shorten("ftp://example.com/file")

        self.assertEqual(status, 400)
        self.assertIn("URL", page)

    def test_unknown_or_malformed_code_returns_not_found(self):
        for path in ("/abc", "/abc-"):
            with self.subTest(path=path):
                status, _, _ = self.request("GET", path)
                self.assertEqual(status, 404)

    def test_forwarded_host_and_proto_are_used_in_short_link(self):
        status, _, page = self.shorten(
            "https://example.com/mobile",
            {
                "X-Forwarded-Host": "mobile.example.test",
                "X-Forwarded-Proto": "https",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn('href="https://mobile.example.test/0"', page)

    def test_home_offers_hash_backend_choice(self):
        status, _, page = self.request("GET", "/")

        self.assertEqual(status, 200)
        self.assertIn('name="backend"', page)
        self.assertIn('value="chaining"', page)
        self.assertIn('value="linear"', page)

    def test_linear_short_links_use_distinct_routes_and_resolve_correctly(self):
        urls = (
            "https://example.com/linear-first",
            "https://example.com/linear-second",
        )
        for expected_code, url in enumerate(urls):
            body = urlencode({"url": url, "backend": "linear"})
            status, _, page = self.request(
                "POST",
                "/shorten",
                body,
                {"Content-Type": "application/x-www-form-urlencoded"},
            )
            self.assertEqual(status, 200)
            self.assertIn(f"/linear/{expected_code}", page)

        for code, url in enumerate(urls):
            status, headers, _ = self.request("GET", f"/linear/{code}")
            self.assertEqual(status, 302)
            self.assertEqual(headers.get("Location"), url)

        status, headers, _ = self.request("GET", "/0")
        self.assertEqual(status, 404)

    def test_linear_table_shows_actual_probe_path_and_horner_calculations(self):
        for url in (
            "https://example.com/a",
            "https://example.com/i",
        ):
            body = urlencode({"url": url, "backend": "linear"})
            self.request(
                "POST",
                "/shorten",
                body,
                {"Content-Type": "application/x-www-form-urlencoded"},
            )

        status, _, page = self.request("GET", "/table?backend=linear")

        self.assertEqual(status, 200)
        self.assertIn("선형 탐지", page)
        self.assertIn("배치 세대", page)
        self.assertIn("최초 해시값", page)
        self.assertIn("호너 해시 계산", page)
        self.assertIn("실제 탐색한 칸 순서", page)
        self.assertIn("충돌한 칸", page)
        self.assertIn("최종 저장 위치", page)
        self.assertIn("탐색 횟수", page)
        self.assertIn('class="slot collision', page)
        self.assertIn('class="slot path', page)
        self.assertIn("(31 ×", page)

    def test_table_shows_actual_collision_chain_and_horner_trace(self):
        first_url = "https://example.com/a"
        second_url = "https://example.com/i"
        self.shorten(first_url)
        self.shorten(second_url)

        status, _, page = self.request("GET", "/table")

        self.assertEqual(status, 200)
        self.assertIn("테이블 크기", page)
        self.assertIn("저장된 항목 수", page)
        self.assertIn("적재율", page)
        self.assertIn("체인 길이: 2", page)
        self.assertIn(first_url, page)
        self.assertIn(second_url, page)
        self.assertIn("→", page)
        self.assertIn("NULL", page)
        self.assertIn('class="bucket collision"', page)
        self.assertIn("호너 해시 계산", page)
        self.assertIn("(31 ×", page)

        table = self.server.shortener.url_to_code_table
        expected_bucket = table.hash_index(first_url)
        expected_last_hash = table.hash_steps(first_url)[-1].result
        self.assertIn(f"최초 버킷 번호: {expected_bucket}", page)
        self.assertIn(f"계산 결과: {expected_last_hash}", page)
        self.assertIn('href="/"', page)


if __name__ == "__main__":
    unittest.main()
