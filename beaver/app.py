import logging
import socket

from beaver.request import Request
from beaver.response import Response

logger = logging.getLogger("beaver")


class App:
    def __init__(self):
        self.routes = {}

    def _route(self, method, path):
        def decorator(handler):
            self.routes[(method, path)] = handler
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
            raw = conn.recv(4096)
            if not raw:
                return
            try:
                req = Request.from_bytes(raw)
                method, path = req.method, req.path
            except Exception:
                logger.exception("failed to parse request")
                res = Response("Bad Request", 400)
            else:
                handler = self.routes.get((req.method, req.path))
                if handler is None:
                    res = Response("Not Found", 404)
                else:
                    try:
                        res = handler(req)
                    except Exception:
                        logger.exception("handler %s %s raised", method, path)
                        res = Response("Internal Server Error", 500)

            conn.sendall(res.to_bytes())
        finally:
            status = getattr(locals().get("res"), "status", 0)
            logger.info('%s - "%s %s" %s', addr[0], method, path, status)

    def run(self, host="127.0.0.1", port=5000):
        if not logging.getLogger().handlers:
            logging.basicConfig(level=logging.INFO, format="%(message)s")

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind((host, port))
            server_socket.listen()
            print(f"Listening on {host}:{port}")

            while True:
                client_conn, client_addr = server_socket.accept()
                with client_conn:
                    self._handle(client_conn, client_addr)
