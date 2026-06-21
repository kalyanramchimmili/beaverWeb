import unittest

from beaver.request import Request


class TestRequest(unittest.TestCase):
    def test_get_no_body(self):
        raw = b"GET /about HTTP/1.1\r\nHost: localhost\r\nUser-Agent: curl\r\n\r\n"
        req = Request.from_bytes(raw)
        self.assertEqual(req.method, "GET")
        self.assertEqual(req.path, "/about")
        self.assertEqual(req.body, b"")

    def test_headers_are_lowercased(self):
        raw = b"GET / HTTP/1.1\r\nHost: localhost\r\nX-Custom: Hello\r\n\r\n"
        req = Request.from_bytes(raw)
        self.assertEqual(req.headers["host"], "localhost")
        self.assertEqual(req.headers["x-custom"], "Hello")
        self.assertNotIn("Host", req.headers)

    def test_post_with_body(self):
        raw = b"POST /users HTTP/1.1\r\nContent-Length: 12\r\n\r\nhello=world!"
        req = Request.from_bytes(raw)
        self.assertEqual(req.method, "POST")
        self.assertEqual(req.path, "/users")
        self.assertEqual(req.body, b"hello=world!")
        self.assertEqual(req.headers["content-length"], "12")

    def test_no_headers(self):
        raw = b"GET / HTTP/1.1\r\n\r\n"
        req = Request.from_bytes(raw)
        self.assertEqual(req.method, "GET")
        self.assertEqual(req.path, "/")
        self.assertEqual(req.headers, {})

    def test_header_value_with_colon(self):
        raw = b"GET / HTTP/1.1\r\nHost: localhost:5000\r\n\r\n"
        req = Request.from_bytes(raw)
        self.assertEqual(req.headers["host"], "localhost:5000")


if __name__ == "__main__":
    unittest.main()
