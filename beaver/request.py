from urllib.parse import urlsplit, parse_qs
import json

class MultiDict(dict):
    def get(self, key, default=None):
        vals = dict.get(self, key)
        return vals[0] if vals else default

    def getlist(self, key):
        return list(dict.get(self, key) or [])


class Request:
    def __init__(self, method, path, query_params, headers, body):
        self.method = method
        self.path = path
        self.query_params = query_params
        self.headers = headers
        self.body = body

    @classmethod
    def from_bytes(cls, raw: bytes) -> "Request":
        head_bytes, _, body = raw.partition(b"\r\n\r\n")
        try:
            head = head_bytes.decode('utf-8')
        except UnicodeDecodeError:
            head = head_bytes.decode('latin-1')

        lines = head.split("\r\n")
        method, target, _ = lines[0].split(" ", 2)
        parsed = urlsplit(target)
        path = parsed.path
        query_params = MultiDict(parse_qs(parsed.query))

        headers = {}
        for line in lines[1:]:
            name, sep, value = line.partition(":")
            if not sep:
                continue
            headers[name.strip().lower()] = value.strip()

        return cls(method, path, query_params, headers, body)

    def json(self):
        if not self.headers.get("content-type", "").startswith("application/json"):
            return None
        return json.loads(self.body)


if __name__ == "__main__":
    raw = b"GET /about HTTP/1.1\r\nHost: localhost\r\nUser-Agent: curl\r\n\r\n"
    req = Request.from_bytes(raw)
    print("method:", req.method)
    print("path:", req.path)
    print("headers:", req.headers)
    print("body:", req.body)

    raw_post = b"POST /users HTTP/1.1\r\nContent-Length: 12\r\n\r\nhello=world!"
    req = Request.from_bytes(raw_post)
    print("method:", req.method)
    print("path:", req.path)
    print("headers:", req.headers)
    print("body:", req.body)
