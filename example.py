from beaver import App, Response, JSONResponse, HTMLResponse

app = App()

@app.get("/")
def home(req):
    return Response("Home page")

@app.get("/about")
def about(req):
    return Response("About page")

@app.get("/hello")
def hello(req):
    name = req.headers.get("x-name", "stranger")
    return Response(f"Hello, {name}!")

@app.get("/json")
def json_route(req):
    return JSONResponse({"hello": "world", "count": 42})

@app.get("/html")
def html_route(req):
    return HTMLResponse("<h1>Hello</h1><p>From beaver.</p>")

@app.get("/boom")
def boom(req):
    raise RuntimeError("kaboom")  # tests the 500 path

if __name__ == "__main__":
    app.run()
