import json
from http import HTTPStatus


class Response:
    content_type = "text/plain; charset=utf-8"

    def __init__(self, body, status=200, headers=None):
        self.body = body
        self.status = status
        self.headers = dict(headers) if headers else {}

    def to_bytes(self) -> bytes:
        encoded_response = self.body if isinstance(self.body, bytes) else self.body.encode("utf-8")

        phrase = HTTPStatus(self.status).phrase
        status_line = f"HTTP/1.1 {self.status} {phrase}"

        self.headers.setdefault("Content-Type", self.content_type)
        self.headers["Content-Length"] = str(len(encoded_response))
        header_lines = [f"{k}: {v}" for k, v in self.headers.items()]

        http_head = "\r\n".join([status_line, *header_lines, "", ""]).encode("utf-8")

        return http_head + encoded_response


class Redirect(Response):
    def __init__(self, location, status=302):
        super().__init__(body="", status=status, headers={"Location": location})


class PermanentRedirect(Redirect):
    def __init__(self, location):
        super().__init__(location, status=301)


class JSONResponse(Response):
    content_type = "application/json"

    def __init__(self, data, status=200, headers=None):
        super().__init__(json.dumps(data), status, headers)


class HTMLResponse(Response):
    content_type = "text/html; charset=utf-8"


if __name__ == "__main__":
    resp = Response("Hello world!")
    print(resp.to_bytes())

    resp = Response("Not found", status=404)
    print(resp.to_bytes())
