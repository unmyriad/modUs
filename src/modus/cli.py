"""Command-line entry points for modus."""

import json
from pathlib import Path
from typing import Annotated

import typer
import yaml
from rich.console import Console
from rich.table import Table

from modus.benchmark import BenchmarkResult, retrieve_ibm_result, run_benchmark
from modus.config.config import BenchmarkSettings, load_settings, settings_yaml
from modus.presentation import RESULT_COLUMNS, result_row

app = typer.Typer(no_args_is_help=False, add_completion=False)
ConfigPath = Annotated[Path | None, typer.Option("--config", "-c", help="Read settings from YAML.")]


def read_config(config: Path | None) -> BenchmarkSettings:
    return load_settings(config) if config else BenchmarkSettings()


def fail(exc: Exception) -> None:
    typer.echo(json.dumps({"error": str(exc)}), err=True)
    raise typer.Exit(2)


def output_report(report: BenchmarkResult, json_out: Path | None, table: bool) -> None:
    payload = report.model_dump_json(indent=2)
    if json_out:
        json_out.write_text(payload + "\n", encoding="utf-8")
    typer.echo(payload)
    if table:
        comparison = Table(*RESULT_COLUMNS, title="Max-Cut comparison")
        for result in report.results:
            comparison.add_row(*result_row(report, result))
        Console(stderr=True).print(comparison)
    if not any(result.status == "ok" for result in report.results):
        raise typer.Exit(1 if any(result.status == "error" for result in report.results) else 0)


@app.callback(invoke_without_command=True)
def root(ctx: typer.Context) -> None:
    """Generate and benchmark Max-Cut problems."""
    if ctx.invoked_subcommand is None:
        tui()


@app.command()
def tui(config: ConfigPath = None) -> None:
    """Open the interactive terminal benchmark."""
    from modus.tui import ModusApp

    try:
        ModusApp(read_config(config)).run()
    except (OSError, ValueError, yaml.YAMLError) as exc:
        fail(exc)


@app.command()
def run(
    config: ConfigPath = None,
    method: Annotated[list[str] | None, typer.Option(help="Repeat to compare methods.")] = None,
    nodes: Annotated[int | None, typer.Option(help="Number of vertices.")] = None,
    probability: Annotated[float | None, typer.Option("--edge-probability")] = None,
    seed: int | None = None,
    json_out: Path | None = None,
    yaml_out: Path | None = None,
    table: bool = False,
) -> None:
    """Run a comparison and write the JSON result to stdout."""
    try:
        data = read_config(config).model_dump()
        for key, value in (
            ("problem_size", nodes),
            ("edge_probability", probability),
            ("seed", seed),
        ):
            if value is not None:
                data["generator"][key] = value
        if method is not None:
            data["methods"] = method
        settings = BenchmarkSettings.model_validate(data).resolved()
        if yaml_out:
            yaml_out.write_text(settings_yaml(settings), encoding="utf-8")
        output_report(run_benchmark(settings), json_out, table)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        fail(exc)


@app.command("ibm-result")
def ibm_result(
    job_id: str, config: ConfigPath, json_out: Path | None = None, table: bool = False
) -> None:
    """Retrieve a submitted IBM job using its original YAML settings."""
    try:
        output_report(retrieve_ibm_result(read_config(config), job_id), json_out, table)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        fail(exc)


@app.command()
def settings(
    config: ConfigPath = None,
    output: Annotated[Path | None, typer.Option("--output", "-o")] = None,
) -> None:
    """Write resolved, validated settings as YAML."""
    try:
        payload = settings_yaml(read_config(config).resolved())
        if output:
            output.write_text(payload, encoding="utf-8")
        else:
            typer.echo(payload, nl=False)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        fail(exc)


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Serve the JSON API and the built showcase on the local machine."""
    try:
        import uvicorn
    except ImportError:
        fail(ValueError("Install the api dependency group before running the server."))
    uvicorn.run("modus.api:app", host=host, port=port)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
