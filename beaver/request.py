class Request:
    def __init__(self, method, path, headers, body):
        self.method = method
        self.path = path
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
        method, path, _ = lines[0].split(" ", 2)

        headers = {}
        for line in lines[1:]:
            name, sep, value = line.partition(":")
            if not sep:
                continue
            headers[name.strip().lower()] = value.strip()

        return cls(method, path, headers, body)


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
