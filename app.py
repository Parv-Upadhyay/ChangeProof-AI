"""Read-only hosted demo. The trusted local runner remains in dashboard.py."""
import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from playground import inspect

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "hosted_reports.json").read_bytes())


@app.middleware("http")
async def response_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
    return response


@app.get("/")
def home():
    html = (ROOT / "dashboard.html").read_text(encoding="utf-8-sig")
    return HTMLResponse(html.replace("<body>", '<body data-hosted="true">')
        .replace("New analysis", "View scenario")
        .replace("Run locally", "View results")
        .replace("Local execution without container isolation", "Recorded test results")
        .replace("Runs pinned tests against a synthetic Users change in temporary directories. "
                 "Only the rename run replaces the local evidence file.",
                 "Explore recorded evidence from the four local test runs. No code runs on selection."))


@app.get("/playground")
def playground_page():
    html = (ROOT / "playground.html").read_text(encoding="utf-8-sig")
    return HTMLResponse(html.replace("on this computer", "on the hosted server")
        .replace("Inputs stay in memory on the hosted server.", "Comparison sends both documents to the server.")
        .replace("2 MiB", "512 KiB"))


@app.get("/dashboard.js")
def dashboard_script():
    return Response((ROOT / "dashboard.js").read_bytes(), media_type="text/javascript")


@app.get("/playground.js")
def playground_script():
    return Response((ROOT / "playground.js").read_bytes(), media_type="text/javascript")


@app.get("/metrics")
def metrics():
    return DATA["metrics"]


@app.get("/latest")
def latest():
    return DATA["runs"]["rename"]


@app.post("/run")
def scenario(request: Request):
    key = request.headers.get("x-scenario", "rename")
    if key not in DATA["runs"]:
        return JSONResponse({"error": "Unknown scenario"}, status_code=400)
    return DATA["runs"][key]


@app.post("/compare")
async def compare_specs(request: Request):
    if request.headers.get("x-changeproof") != "demo":
        return JSONResponse({"error": "Use the playground to compare documents."}, status_code=403)
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > 524288:
            return JSONResponse({"error": "Hosted limit is 512 KiB combined."}, status_code=413)
        raw.extend(chunk)
    try:
        return JSONResponse(inspect(raw))
    except (ValueError, TypeError, AttributeError, IndexError, KeyError, RecursionError, OverflowError):
        return JSONResponse({"error": "Check JSON, OpenAPI versions and local references."}, status_code=422)
