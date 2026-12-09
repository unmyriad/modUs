"""JSON benchmark endpoints and a live NDJSON progress stream."""

import json
from collections.abc import Callable
from functools import partial
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
from typing import Annotated

import yaml
from fastapi import APIRouter, Body, FastAPI, HTTPException
from fastapi.responses import Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from modus.benchmark import (
    BenchmarkResult,
    EventSink,
    method_catalog,
    retrieve_ibm_result,
    run_benchmark,
)
from modus.config.config import BenchmarkSettings, settings_yaml
from modus.scaling import ScalingReport, ScalingSettings, run_scaling_study

app = FastAPI(title="modus Max-Cut", version="0.1.0")
api = APIRouter(prefix="/api/v1")


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@api.get("/methods")
def methods() -> list[dict]:
    return method_catalog()


@api.get("/settings")
def default_settings() -> BenchmarkSettings:
    return BenchmarkSettings().resolved()


@api.post("/settings/from-yaml")
def import_settings(data: Annotated[str, Body(media_type="application/yaml")]) -> BenchmarkSettings:
    try:
        document = yaml.safe_load(data)
        return BenchmarkSettings.model_validate({} if document is None else document).resolved()
    except (ValueError, yaml.YAMLError) as exc:
        raise HTTPException(422, str(exc)) from exc


@api.post(
    "/settings/to-yaml",
    response_class=Response,
    responses={200: {"content": {"application/yaml": {}}}},
)
def export_settings(settings: BenchmarkSettings) -> Response:
    return Response(settings_yaml(settings.resolved()), media_type="application/yaml")


@api.post("/solve")
def solve(settings: BenchmarkSettings) -> BenchmarkResult:
    return run_benchmark(settings)


class StreamClosed(Exception):
    """The browser ended its live connection."""


def progress_stream(run: Callable[[EventSink], object]):
    queue: Queue[dict | None] = Queue()
    closed = Event()

    def emit(event: dict) -> None:
        if closed.is_set():
            raise StreamClosed
        queue.put(event)

    def worker() -> None:
        try:
            run(emit)
        except StreamClosed:
            pass
        except Exception as exc:  # noqa: BLE001 - finish the stream with a JSON error.
            queue.put({"type": "error", "message": str(exc)})
        finally:
            queue.put(None)

    Thread(target=worker, name="modus-benchmark", daemon=True).start()
    try:
        while True:
            try:
                event = queue.get(timeout=5)
            except Empty:
                event = {"type": "heartbeat"}
            if event is None:
                return
            yield json.dumps(event, separators=(",", ":")) + "\n"
    finally:
        closed.set()


def stream_response(run: Callable[[EventSink], object]) -> StreamingResponse:
    return StreamingResponse(
        progress_stream(run),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@api.post(
    "/solve/stream",
    response_class=StreamingResponse,
    responses={200: {"content": {"application/x-ndjson": {}}}},
)
def solve_stream(settings: BenchmarkSettings) -> StreamingResponse:
    return stream_response(partial(run_benchmark, settings))


@api.post("/scaling")
def scaling(settings: ScalingSettings) -> ScalingReport:
    try:
        return run_scaling_study(settings)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc


@api.post(
    "/scaling/stream",
    response_class=StreamingResponse,
    responses={200: {"content": {"application/x-ndjson": {}}}},
)
def scaling_stream(settings: ScalingSettings) -> StreamingResponse:
    return stream_response(partial(run_scaling_study, settings))


@api.post("/ibm/jobs/{job_id}/result")
def ibm_job_result(job_id: str, settings: BenchmarkSettings) -> BenchmarkResult:
    try:
        return retrieve_ibm_result(settings, job_id)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


app.include_router(api)
showcase = Path.cwd() / "web" / "dist"
if (showcase / "index.html").is_file():
    app.mount("/", StaticFiles(directory=showcase, html=True), name="showcase")
else:
    app.add_api_route("/", health)
