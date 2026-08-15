import logging
import os
import socket
from concurrent.futures import ThreadPoolExecutor

from jinja2 import Environment, FileSystemLoader, TemplateNotFound, select_autoescape

from beaver.request import Request
from beaver.response import HTMLResponse, Response

logger = logging.getLogger("beaver")

PACKAGE_TEMPLATES = os.path.join(os.path.dirname(__file__), "templates")
PACKAGE_STATIC = os.path.join(os.path.dirname(__file__), "static")


class App:
    def __init__(self, templates_dir="templates"):
        from beaver import __version__
        self.routes = []
        self._env = Environment(
            loader=FileSystemLoader([templates_dir, PACKAGE_TEMPLATES]),
            autoescape=select_autoescape(["html", "xml"]),
        )
        self._env.globals["beaver_version"] = __version__
        self._register_package_static()

    def _register_package_static(self):
        @self.get("/static/beaverWeb.png")
        def _beaver_logo(req):
            with open(os.path.join(PACKAGE_STATIC, "beaverWeb.png"), "rb") as f:
                return Response(f.read(), headers={"Content-Type": "image/png"})

    def render_template(self, template_name, status=200, headers=None, **kwargs):
        try:
            template = self._env.get_template(template_name)
        except TemplateNotFound as e:
            raise FileNotFoundError(f"Template not found: {template_name}") from e
        return HTMLResponse(body=template.render(**kwargs), status=status, headers=headers)

    def _error_response(self, status, fallback_body, **context):
        try:
            return self.render_template(f"{status}.html", status=status, **context)
        except Exception:
            return Response(fallback_body, status)

    @staticmethod
    def _break_segments(path: str) -> list[str]:
        return [seg for seg in path.split("/") if seg]

    def _route(self, method, path):
        def decorator(handler):
            segments = self._break_segments(path)
            self.routes.append((method, segments, handler))
            return handler

        return decorator

    def get(self, path):
        return self._route("GET", path)

    def post(self, path):
        return self._route("POST", path)

    def put(self, path):
        return self._route("PUT", path)

    def patch(self, path):
        return self._route("PATCH", path)

    def delete(self, path):
        return self._route("DELETE", path)

    def _handle(self, conn, addr):
        method = path = "?"
        try:
            raw = b""
            while b"\r\n\r\n" not in raw:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                raw += chunk
            if not raw:
                return

            try:
                # split and read header and body
                header_bytes, body_ready = raw.split(b"\r\n\r\n", 1)
                # Parse header
                req = Request.parse_header(header_bytes)
                method, path = req.method, req.path

                content_length = int(req.headers.get("content-length", 0))
                body_bytes = body_ready  # See how many we read and how many is left
                while len(body_bytes) < content_length:
                    needed_bytes = content_length - len(body_bytes)
                    chunk = conn.recv(min(4096, needed_bytes))
                    if not chunk:
                        break
                    body_bytes += chunk
                body_bytes = body_bytes[:content_length]
                req.attach_body(body_bytes)

                handler = None
                allowed_methods = set()
                req_segments = self._break_segments(req.path)

                for route_method, route_segments, h in self.routes:
                    if len(route_segments) != len(req_segments):
                        continue

                    matched = True
                    extracted_params = {}

                    for r_seg, req_seg in zip(route_segments, req_segments):
                        if r_seg.startswith("{") and r_seg.endswith("}"):
                            param_name = r_seg[1:-1]
                            extracted_params[param_name] = req_seg
                        elif r_seg != req_seg:
                            matched = False
                            break

                    if not matched:
                        continue

                    if route_method == req.method:
                        req.path_params = extracted_params
                        handler = h
                        break
                    else:
                        allowed_methods.add(route_method)

            except Exception:
                logger.exception("failed to parse request")
                res = Response("Bad Request", 400)
            else:
                if handler is None:
                    if allowed_methods:
                        res = Response(
                            "Method Not Allowed",
                            405,
                            headers={"Allow": ", ".join(sorted(allowed_methods))},
                        )
                    else:
                        res = self._error_response(404, "Not Found", path=req.path)
                else:
                    try:
                        res = handler(req)
                    except Exception:
                        logger.exception("handler %s %s raised", method, path)
                        res = self._error_response(500, "Internal Server Error")

            conn.sendall(res.to_bytes())
        except (ConnectionError, TimeoutError) as e:
            logger.debug("client dropped: %s", e)
        except OSError:
            logger.warning("socket error", exc_info=True)
        except Exception:
            logger.exception("unexpected error while handling request")
        finally:
            status = getattr(locals().get("res"), "status", 0)
            logger.info('%s - "%s %s" %s', addr[0], method, path, status)
            conn.close()

    def run(self, host="127.0.0.1", port=5000, max_workers=None):
        if not logging.getLogger().handlers:
            logging.basicConfig(level=logging.INFO, format="%(message)s")

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind((host, port))
            server_socket.listen()
            print(f"Listening on http://{host}:{port}")

            if max_workers is None:
                max_workers = 50

            with ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="beaver") as pool:
                while True:
                    client_conn, client_addr = server_socket.accept()
                    pool.submit(self._handle, client_conn, client_addr)
