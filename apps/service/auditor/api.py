from typing import Annotated, Any
from uuid import uuid4

from fastapi import Body, Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .config import load_runtime
from .evidence import Problem, Source


def create_app(evidence, sources):
    app = FastAPI(title="AI Billing Auditor", version="1")

    @app.middleware("http")
    async def identify(request, call_next):
        request.state.request_id = str(uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @app.exception_handler(Problem)
    async def on_problem(request: Request, exc: Problem):
        headers = {"WWW-Authenticate": "Bearer"} if exc.status == 401 else {}
        return JSONResponse({"code": exc.code, "message": exc.code.replace("_", " "),
                             "errors": exc.errors, "retryable": False,
                             "request_id": request.state.request_id}, status_code=exc.status, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        fields = [{"field": ".".join(map(str, item["loc"])), "reason": item["type"]}
                  for item in exc.errors()]
        return await on_problem(request, Problem(422, "invalid_request", fields))

    def authenticated(authorization: Annotated[str | None, Header()] = None):
        return sources.authenticate(authorization)

    Actor = Annotated[Source, Depends(authenticated)]
    Key = Annotated[str | None, Header(alias="Idempotency-Key")]

    @app.post("/v1/usage/batches", status_code=202)
    def batch(source: Actor, body: Annotated[Any, Body()], key: Key = None):
        return evidence.submit_batch(source, key, body)

    @app.post("/v1/usage/manifests", status_code=202)
    def manifest(source: Actor, body: Annotated[Any, Body()], key: Key = None):
        return evidence.submit_manifest(source, key, body)

    @app.get("/v1/jobs/{job_id}")
    def job(job_id: str, source: Actor):
        return evidence.job(source, job_id)

    @app.get("/v1/usage/period")
    def period(start: str, end_exclusive: str, source: Actor):
        return evidence.period(source, start, end_exclusive)

    return app


def app_factory():
    return create_app(*load_runtime())
