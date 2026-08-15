from beaver import App, Response, JSONResponse, HTMLResponse, Redirect

app = App()


@app.get("/")
def home(req):
    return app.render_template("welcome.html")


@app.get("/hello")
def hello(req):
    name = req.query_params.get("name", "stranger")
    return Response(f"Hello, {name}!")


@app.get("/users/{id}")
def user_detail(req):
    return JSONResponse({"id": req.path_params["id"]})


@app.get("/users/{uid}/posts/{pid}")
def user_post(req):
    return JSONResponse(req.path_params)


@app.get("/search")
def search(req):
    return JSONResponse({
        "query": req.query_params.get("q", ""),
        "tags": req.query_params.getlist("tag"),
    })


@app.post("/echo")
def echo(req):
    return JSONResponse(req.json() or {})


@app.get("/html")
def html_route(req):
    return HTMLResponse("<h1>Hello</h1><p>From beaver.</p>")


@app.get("/old-home")
def old_home(req):
    return Redirect("/", status=301)


@app.get("/404-demo")
def not_found(req):
    return app.render_template("404.html", status=404, path=req.path)


@app.get("/500-demo")
def server_error(req):
    return app.render_template("500.html", status=500)


@app.get("/boom")
def boom(req):
    raise RuntimeError("kaboom")


if __name__ == "__main__":
    app.run()
