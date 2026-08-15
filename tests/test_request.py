import unittest

from beaver.request import Request


class TestRequest(unittest.TestCase):
    def test_get_no_body(self):
        raw = b"GET /about HTTP/1.1\r\nHost: localhost\r\nUser-Agent: curl\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.method, "GET")
        self.assertEqual(req.path, "/about")
        self.assertEqual(req.body, b"")

    def test_headers_are_lowercased(self):
        raw = b"GET / HTTP/1.1\r\nHost: localhost\r\nX-Custom: Hello\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.headers["host"], "localhost")
        self.assertEqual(req.headers["x-custom"], "Hello")
        self.assertNotIn("Host", req.headers)

    def test_post_with_body(self):
        raw = b"POST /users HTTP/1.1\r\nContent-Length: 12\r\n\r\nhello=world!"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.method, "POST")
        self.assertEqual(req.path, "/users")
        self.assertEqual(req.body, b"hello=world!")
        self.assertEqual(req.headers["content-length"], "12")

    def test_no_headers(self):
        raw = b"GET / HTTP/1.1\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.method, "GET")
        self.assertEqual(req.path, "/")
        self.assertEqual(req.headers, {})

    def test_header_value_with_colon(self):
        raw = b"GET / HTTP/1.1\r\nHost: localhost:5000\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.headers["host"], "localhost:5000")

    def test_query_string_parsed(self):
        raw = b"GET /users?id=5&role=admin HTTP/1.1\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.path, "/users")  # no ?id=... anymore
        self.assertEqual(req.query_params, {'id': ['5'], 'role': ['admin']})

    def test_no_query_string(self):
        raw = b"GET /users HTTP/1.1\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.path, "/users")
        self.assertEqual(req.query_params, {})

    def test_url_encoded_query(self):
        raw = b"GET /search?q=hello%20world HTTP/1.1\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.query_params, {'q': ['hello world']})  # decoded

    def test_multi_value_query_key(self):
        raw = b"GET /posts?tag=python&tag=web&tag=async HTTP/1.1\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.query_params, {'tag': ['python', 'web', 'async']})

    def test_query_get_returns_single_value(self):
        raw = b"GET /users?id=5 HTTP/1.1\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.query_params.get("id"), "5")
        self.assertEqual(req.query_params.get("missing", "x"), "x")

    def test_query_getlist_returns_all_values(self):
        raw = b"GET /posts?tag=a&tag=b HTTP/1.1\r\n\r\n"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.query_params.getlist("tag"), ["a", "b"])
        self.assertEqual(req.query_params.getlist("missing"), [])

    def test_json_body_parsed(self):
        raw = (
            b"POST /users HTTP/1.1\r\n"
            b"Content-Type: application/json\r\n"
            b"Content-Length: 24\r\n"
            b"\r\n"
            b'{"name":"kalyan","n":5}'
        )
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.json(), {"name": "kalyan", "n": 5})

    def test_json_returns_none_when_content_type_missing(self):
        raw = b"POST /users HTTP/1.1\r\n\r\n{}"
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertIsNone(req.json())

    def test_json_handles_charset(self):
        raw = (
            b"POST /users HTTP/1.1\r\n"
            b"Content-Type: application/json; charset=utf-8\r\n\r\n"
            b'{"ok":true}'
        )
        head_bytes, _, body_bytes = raw.partition(b"\r\n\r\n")
        req = Request.parse_header(head_bytes)
        req.attach_body(body_bytes)
        self.assertEqual(req.json(), {"ok": True})


if __name__ == "__main__":
    unittest.main()
