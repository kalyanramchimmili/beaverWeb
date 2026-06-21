# BeaverWeb 🦫

A lightweight Python micro web framework built for simplicity.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)  ![License](https://img.shields.io/badge/license-MIT-yellow)

```python
from beaver import App, Response, JSONResponse, HTMLResponse

app = App()


@app.get("/")
def home(req):
    return Response("Home page")


@app.get("/json")
def json_route(req):
    return JSONResponse({"hello": "world"})


@app.get("/html")
def html_route(req):
    return HTMLResponse("<h1>Hello</h1>")


if __name__ == "__main__":
    app.run()
```

```
python example.py
curl http://127.0.0.1:5000/
```

Run the tests:

```
python -m unittest discover
```

## What's implemented

- Routing decorators: `@app.get`, `@app.post`, `@app.put`, `@app.patch`, `@app.delete`
- Request parsing: method, path, headers (case-insensitive), body
- Response types: `Response`, `JSONResponse`, `HTMLResponse`
- 400 / 404 / 500 error handling with tracebacks in logs
- Access logging

## What's not (yet)

- Path parameters (`/users/{id}`)
- Query string parsing
- JSON request body helper (`req.json()`)
- Middleware
- ASGI / async handlers
- Dependency injection

## Project layout

```
beaver/
├── __init__.py     # public API
├── request.py      # bytes -> Request
├── response.py     # Response -> bytes
└── app.py          # routes, decorators, socket loop, dispatch
```

Requires Python 3.10+.
