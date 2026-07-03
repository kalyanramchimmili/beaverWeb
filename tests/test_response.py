import json
import unittest

from beaver.response import Response, JSONResponse, HTMLResponse, Redirect, PermanentRedirect


class TestResponse(unittest.TestCase):
    def test_plain_response(self):
        out = Response("Hello world!").to_bytes()
        self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"))
        self.assertIn(b"Content-Type: text/plain; charset=utf-8\r\n", out)
        self.assertIn(b"Content-Length: 12\r\n", out)
        self.assertTrue(out.endswith(b"\r\n\r\nHello world!"))

    def test_status_phrase(self):
        out = Response("Not found", 404).to_bytes()
        self.assertTrue(out.startswith(b"HTTP/1.1 404 Not Found\r\n"))

    def test_content_length_is_byte_count_not_char_count(self):
        out = Response("café").to_bytes()
        self.assertIn(b"Content-Length: 5\r\n", out)
        self.assertTrue(out.endswith("café".encode("utf-8")))

    def test_custom_headers_preserved(self):
        out = Response("ok", headers={"X-Custom": "v"}).to_bytes()
        self.assertIn(b"X-Custom: v\r\n", out)

    def test_user_can_override_content_type(self):
        out = Response("ok", headers={"Content-Type": "text/csv"}).to_bytes()
        self.assertIn(b"Content-Type: text/csv\r\n", out)
        self.assertNotIn(b"text/plain", out)

    def test_content_length_always_overridden(self):
        out = Response("hello", headers={"Content-Length": "999"}).to_bytes()
        self.assertIn(b"Content-Length: 5\r\n", out)
        self.assertNotIn(b"Content-Length: 999\r\n", out)


class TestJSONResponse(unittest.TestCase):
    def test_serializes_dict(self):
        out = JSONResponse({"hello": "world", "n": 1}).to_bytes()
        self.assertIn(b"Content-Type: application/json\r\n", out)
        head, _, body = out.partition(b"\r\n\r\n")
        self.assertEqual(json.loads(body), {"hello": "world", "n": 1})

    def test_serializes_list(self):
        out = JSONResponse([1, 2, 3]).to_bytes()
        _, _, body = out.partition(b"\r\n\r\n")
        self.assertEqual(json.loads(body), [1, 2, 3])


class TestHTMLResponse(unittest.TestCase):
    def test_html_content_type(self):
        out = HTMLResponse("<h1>Hi</h1>").to_bytes()
        self.assertIn(b"Content-Type: text/html; charset=utf-8\r\n", out)
        self.assertTrue(out.endswith(b"\r\n\r\n<h1>Hi</h1>"))


class TestRedirect(unittest.TestCase):
    def test_temporary_redirect_default(self):
        out = Redirect("/new").to_bytes()
        self.assertTrue(out.startswith(b"HTTP/1.1 302 Found\r\n"))
        self.assertIn(b"Location: /new\r\n", out)

    def test_permanent_redirect_via_status(self):
        out = Redirect("/new", status=301).to_bytes()
        self.assertTrue(out.startswith(b"HTTP/1.1 301 Moved Permanently\r\n"))
        self.assertIn(b"Location: /new\r\n", out)

    def test_permanent_redirect_class(self):
        out = PermanentRedirect("/new").to_bytes()
        self.assertTrue(out.startswith(b"HTTP/1.1 301 Moved Permanently\r\n"))
        self.assertIn(b"Location: /new\r\n", out)

    def test_redirect_has_empty_body(self):
        out = Redirect("/new").to_bytes()
        self.assertTrue(out.endswith(b"\r\n\r\n"))
        self.assertIn(b"Content-Length: 0\r\n", out)


if __name__ == "__main__":
    unittest.main()
