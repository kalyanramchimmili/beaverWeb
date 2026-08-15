import json
import unittest

from beaver.app import App
from beaver.response import Response, JSONResponse, HTMLResponse, Redirect


class FakeConn:
    """Fake socket for testing _handle without real network I/O."""

    def __init__(self, incoming: bytes):
        self._incoming = incoming
        self.sent = b""

    def recv(self, n):
        chunk = self._incoming[:n]
        self._incoming = self._incoming[n:]
        return chunk

    def sendall(self, data):
        self.sent += data

    def close(self):
        pass


class RoutingBase(unittest.TestCase):
    def setUp(self):
        self.app = App()

    def _run(self, raw: bytes):
        """Feed raw HTTP bytes into _handle; return (status, body, head)."""
        conn = FakeConn(raw)
        self.app._handle(conn, ("127.0.0.1", 0))
        head, _, body = conn.sent.partition(b"\r\n\r\n")
        status_line = head.split(b"\r\n")[0]
        status = int(status_line.split(b" ")[1])
        return status, body, head


class StaticRoutes(RoutingBase):
    def test_get(self):
        @self.app.get("/hello")
        def h(req):
            return Response("hi")

        status, body, _ = self._run(b"GET /hello HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"hi")

    def test_get_extra_slash(self):
        @self.app.get("//hello")
        def h(req):
            return Response("hi")

        status, body, _ = self._run(b"GET /hello HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"hi")

    def test_post(self):
        @self.app.post("/create")
        def h(req):
            return Response("created", 201)

        status, body, _ = self._run(b"POST /create HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 201)
        self.assertEqual(body, b"created")

    def test_put(self):
        @self.app.put("/update")
        def h(req):
            return Response("updated")

        status, body, _ = self._run(b"PUT /update HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"updated")

    def test_put_extraslash(self):
        @self.app.put("/update/")
        def h(req):
            return Response("updated")

        status, body, _ = self._run(b"PUT /update HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"updated")

    def test_put_twoextraslash(self):
        @self.app.put("/update//")
        def h(req):
            return Response("updated")

        status, body, _ = self._run(b"PUT /update HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"updated")

    def test_patch(self):
        @self.app.patch("/edit")
        def h(req):
            return Response("edited")

        status, body, _ = self._run(b"PATCH /edit HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"edited")

    def test_delete(self):
        @self.app.delete("/remove")
        def h(req):
            return Response("gone")

        status, body, _ = self._run(b"DELETE /remove HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"gone")

    def test_root_path(self):
        @self.app.get("/")
        def h(req):
            return Response("root")

        status, body, _ = self._run(b"GET / HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"root")

    def test_404_unknown_path(self):
        @self.app.get("/hello")
        def h(req):
            return Response("hi")

        status, _, _ = self._run(b"GET /world HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 404)

    def test_405_wrong_method(self):
        @self.app.get("/x")
        def h(req):
            return Response("x")

        status, _, head = self._run(b"POST /x HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 405)
        self.assertIn(b"Allow: GET", head)

    def test_405_lists_all_allowed_methods(self):
        @self.app.get("/x")
        def g(req):
            return Response("g")

        @self.app.put("/x")
        def p(req):
            return Response("p")

        status, _, head = self._run(b"DELETE /x HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 405)
        self.assertIn(b"Allow: GET, PUT", head)

    def test_request_trailing_slash_matches(self):
        # client sends /hello/ - registration was clean /hello
        @self.app.get("/hello")
        def h(req):
            return Response("hi")

        status, body, _ = self._run(b"GET /hello/ HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"hi")

    def test_request_double_leading_slash_returns_404(self):
        # urlsplit treats "//hello" as authority "hello" + empty path,
        # so req.path is "" and doesn't match /hello.
        @self.app.get("/hello")
        def h(req):
            return Response("hi")

        status, _, _ = self._run(b"GET //hello HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 404)

    def test_root_double_slash_matches(self):
        # both / and // collapse to [] segments
        @self.app.get("/")
        def h(req):
            return Response("root")

        status, body, _ = self._run(b"GET // HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"root")

    def test_404_segments_do_not_fuse(self):
        # /hello must NOT match /helloworld - matcher compares whole segments
        @self.app.get("/hello")
        def h(req):
            return Response("hi")

        status, _, _ = self._run(b"GET /helloworld HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 404)


class PathParams(RoutingBase):
    def test_single_param(self):
        captured = {}

        @self.app.get("/users/{id}")
        def h(req):
            captured.update(req.path_params)
            return Response("ok")

        status, _, _ = self._run(b"GET /users/42 HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(captured, {"id": "42"})

    def test_multi_param(self):
        captured = {}

        @self.app.get("/users/{uid}/posts/{pid}")
        def h(req):
            captured.update(req.path_params)
            return Response("ok")

        status, _, _ = self._run(b"GET /users/7/posts/hello HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(captured, {"uid": "7", "pid": "hello"})

    def test_multi_param_with_slashes(self):
        captured = {}

        @self.app.get("/users/{uid}//posts/{pid}/")
        def h(req):
            captured.update(req.path_params)
            return Response("ok")

        status, _, _ = self._run(b"GET /users/7/posts/hello HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(captured, {"uid": "7", "pid": "hello"})

    def test_param_value_with_dots_and_dashes(self):
        captured = {}

        @self.app.get("/files/{name}")
        def h(req):
            captured.update(req.path_params)
            return Response("ok")

        status, _, _ = self._run(b"GET /files/my-file.txt HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(captured, {"name": "my-file.txt"})

    def test_404_extra_segment(self):
        @self.app.get("/users/{id}")
        def h(req):
            return Response("ok")

        status, _, _ = self._run(b"GET /users/42/extra HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 404)

    def test_404_missing_segment(self):
        @self.app.get("/users/{id}")
        def h(req):
            return Response("ok")

        status, _, _ = self._run(b"GET /users HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 404)

    def test_path_param_post(self):
        # dynamic paths work with non-GET methods too
        captured = {}

        @self.app.post("/users/{id}/comments")
        def h(req):
            captured.update(req.path_params)
            return Response("ok", 201)

        status, _, _ = self._run(b"POST /users/9/comments HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 201)
        self.assertEqual(captured, {"id": "9"})

    def test_request_trailing_slash_on_dynamic_route(self):
        captured = {}

        @self.app.get("/users/{id}")
        def h(req):
            captured.update(req.path_params)
            return Response("ok")

        status, _, _ = self._run(b"GET /users/42/ HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(captured, {"id": "42"})

    def test_405_wrong_method_on_dynamic_route(self):
        @self.app.get("/users/{id}")
        def h(req):
            return Response("ok")

        status, _, head = self._run(b"POST /users/42 HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 405)
        self.assertIn(b"Allow: GET", head)


class Precedence(RoutingBase):
    def test_static_wins_when_registered_first(self):
        @self.app.get("/users/me")
        def me(req):
            return Response("me")

        @self.app.get("/users/{id}")
        def by_id(req):
            return Response("by_id")

        status, body, _ = self._run(b"GET /users/me HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"me")

    def test_dynamic_shadows_static_when_registered_first(self):
        # Documents current "first registered wins" behaviour:
        # dynamic route registered first captures /users/me as id="me".
        @self.app.get("/users/{id}")
        def by_id(req):
            return Response(f"id={req.path_params['id']}")

        @self.app.get("/users/me")
        def me(req):
            return Response("me")

        status, body, _ = self._run(b"GET /users/me HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"id=me")

    def test_dynamic_still_matches_other_values(self):
        @self.app.get("/users/me")
        def me(req):
            return Response("me")

        @self.app.get("/users/{id}")
        def by_id(req):
            return Response(f"id={req.path_params['id']}")

        status, body, _ = self._run(b"GET /users/42 HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"id=42")


class BodyAndQuery(RoutingBase):
    def test_post_receives_body(self):
        seen = {}

        @self.app.post("/echo")
        def h(req):
            seen["body"] = req.body
            return Response("ok")

        raw = b"POST /echo HTTP/1.1\r\nContent-Length: 5\r\n\r\nhello"
        status, _, _ = self._run(raw)
        self.assertEqual(status, 200)
        self.assertEqual(seen["body"], b"hello")

    def test_json_body_parsed(self):
        seen = {}

        @self.app.post("/echo")
        def h(req):
            seen["json"] = req.json()
            return Response("ok")

        raw = (
            b"POST /echo HTTP/1.1\r\n"
            b"Content-Type: application/json\r\n"
            b"Content-Length: 8\r\n"
            b"\r\n"
            b'{"n": 5}'
        )
        status, _, _ = self._run(raw)
        self.assertEqual(status, 200)
        self.assertEqual(seen["json"], {"n": 5})

    def test_query_params_single_and_list(self):
        seen = {}

        @self.app.get("/search")
        def h(req):
            seen["q"] = req.query_params.get("q")
            seen["tags"] = req.query_params.getlist("tag")
            return Response("ok")

        status, _, _ = self._run(b"GET /search?q=hello&tag=py&tag=web HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(seen["q"], "hello")
        self.assertEqual(seen["tags"], ["py", "web"])

    def test_path_params_and_query_together(self):
        seen = {}

        @self.app.get("/users/{id}")
        def h(req):
            seen["id"] = req.path_params["id"]
            seen["verbose"] = req.query_params.get("verbose")
            return Response("ok")

        status, _, _ = self._run(b"GET /users/9?verbose=1 HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertEqual(seen["id"], "9")
        self.assertEqual(seen["verbose"], "1")


class ResponseTypes(RoutingBase):
    def test_json_response(self):
        @self.app.get("/j")
        def h(req):
            return JSONResponse({"ok": True, "n": 3})

        status, body, head = self._run(b"GET /j HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertIn(b"Content-Type: application/json", head)
        self.assertEqual(json.loads(body), {"ok": True, "n": 3})

    def test_html_response(self):
        @self.app.get("/h")
        def h(req):
            return HTMLResponse("<h1>Hi</h1>")

        status, body, head = self._run(b"GET /h HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertIn(b"Content-Type: text/html", head)
        self.assertEqual(body, b"<h1>Hi</h1>")

    def test_redirect_default_302(self):
        @self.app.get("/old")
        def h(req):
            return Redirect("/new")

        status, _, head = self._run(b"GET /old HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 302)
        self.assertIn(b"Location: /new", head)

    def test_redirect_permanent_301(self):
        @self.app.get("/old")
        def h(req):
            return Redirect("/new", status=301)

        status, _, head = self._run(b"GET /old HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 301)
        self.assertIn(b"Location: /new", head)


class ErrorHandling(RoutingBase):
    def test_handler_exception_returns_500(self):
        @self.app.get("/boom")
        def h(req):
            raise RuntimeError("kaboom")

        status, body, _ = self._run(b"GET /boom HTTP/1.1\r\n\r\n")
        self.assertEqual(status, 500)
        self.assertIn(b"500", body)   # rendered from packaged 500.html

    def test_malformed_request_returns_400(self):
        # request line "GET" has no space -> unpacking method/target/version fails
        status, body, _ = self._run(b"GET\r\n\r\n")
        self.assertEqual(status, 400)
        self.assertEqual(body, b"Bad Request")


if __name__ == "__main__":
    unittest.main()
