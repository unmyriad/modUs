"""Textual interface for running and comparing Max-Cut methods."""

from pathlib import Path
from typing import ClassVar

from textual import on, work
from textual.app import App, ComposeResult
from textual.containers import Grid, Horizontal, Vertical, VerticalScroll
from textual.events import Resize
from textual.widgets import Button, DataTable, Footer, Input, Label, RichLog, SelectionList, Static

from modus.benchmark import METHOD_LABELS, BenchmarkResult, MethodResult, run_benchmark
from modus.config.config import BenchmarkSettings, GeneratorSettings, settings_yaml
from modus.presentation import RESULT_COLUMNS, result_row


class ModusApp(App):
    TITLE = "modus"
    SUB_TITLE = "Max-Cut benchmark"
    BINDINGS: ClassVar = [
        ("ctrl+r", "run_benchmark", "Run benchmark"),
        ("ctrl+y", "save_settings", "Save YAML"),
        ("ctrl+j", "save_results", "Save JSON"),
        ("q", "quit", "Quit"),
    ]
    CSS = """
    Screen { background: #0c151a; color: #e1eef1; }
    VerticalScroll { padding: 1 2; }
    #heading { color: #64ebba; text-style: bold; margin-bottom: 1; }
    #workspace { height: auto; }
    #controls { width: 40; height: auto; margin-right: 2; }
    #output { width: 1fr; height: auto; }
    .narrow #workspace { layout: vertical; }
    .narrow #controls { width: 100%; margin-right: 0; }
    #settings { height: auto; grid-size: 3; grid-columns: 1fr 1fr 1fr; grid-gutter: 0 2; }
    Label { color: #a7bec7; }
    Input { margin-bottom: 1; }
    SelectionList { height: 7; margin-bottom: 1; border: round #28515a; }
    #actions { height: auto; margin-bottom: 1; }
    Button { margin-right: 1; }
    #status { color: #64ebba; height: auto; margin-bottom: 1; }
    DataTable { height: 8; border: round #28515a; margin-bottom: 1; }
    RichLog { height: 6; border: round #28515a; }
    """

    def __init__(self, settings: BenchmarkSettings):
        super().__init__()
        self.settings = settings
        self.report: BenchmarkResult | None = None
        self.active_report: BenchmarkResult | None = None
        self.running = False

    def compose(self) -> ComposeResult:
        generator = self.settings.generator
        with VerticalScroll():
            yield Static("Max-Cut benchmark", id="heading")
            with Horizontal(id="workspace"):
                with Vertical(id="controls"):
                    with Grid(id="settings"):
                        yield Label("Nodes")
                        yield Label("Edge prob.")
                        yield Label("Seed")
                        yield Input(str(generator.problem_size), type="integer", id="nodes")
                        yield Input(
                            str(generator.edge_probability), type="number", id="probability"
                        )
                        seed = "" if generator.seed is None else str(generator.seed)
                        yield Input(seed, placeholder="Random", type="integer", id="seed")
                    yield Label("Solution methods")
                    yield SelectionList(
                        *(
                            (label, method, method in self.settings.methods)
                            for method, label in METHOD_LABELS.items()
                        ),
                        id="methods",
                    )
                    yield Button("Run benchmark", id="run", variant="success")
                with Vertical(id="output"):
                    yield Static("Ready", id="status")
                    yield DataTable(id="results", cursor_type="row")
                    with Horizontal(id="actions"):
                        yield Button("Save YAML", id="yaml")
                        yield Button("Save JSON", id="json", disabled=True)
                    yield RichLog(id="activity", wrap=True)
        yield Footer()

    def on_mount(self) -> None:
        self.query_one(DataTable).add_columns(*RESULT_COLUMNS)
        self.set_class(self.size.width < 126, "narrow")

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width < 126, "narrow")

    def current_settings(self) -> BenchmarkSettings:
        seed = self.query_one("#seed", Input).value
        generator = GeneratorSettings(
            problem_size=self.query_one("#nodes", Input).value,
            edge_probability=self.query_one("#probability", Input).value,
            seed=seed or None,
        )
        return BenchmarkSettings.model_validate(
            {
                **self.settings.model_dump(),
                "generator": generator.model_dump(),
                "methods": self.query_one(SelectionList).selected,
            }
        )

    @on(Button.Pressed, "#run")
    def action_run_benchmark(self) -> None:
        if self.running:
            return
        try:
            settings = self.current_settings()
        except ValueError as exc:
            self.notify(str(exc), severity="error")
            return
        self.report = None
        self.running = True
        self.query_one("#run", Button).disabled = True
        self.query_one("#json", Button).disabled = True
        self.query_one(DataTable).clear()
        self.query_one(RichLog).clear()
        self.run_in_worker(settings)

    @work(thread=True)
    def run_in_worker(self, settings: BenchmarkSettings) -> None:
        try:
            report = run_benchmark(
                settings, lambda event: self.call_from_thread(self.show_event, event)
            )
            self.call_from_thread(self.finish_run, report)
        except Exception as exc:  # noqa: BLE001 - restore controls after a worker failure.
            self.call_from_thread(self.finish_run, None, str(exc))

    def show_event(self, event: dict) -> None:
        kind = event["type"]
        status = self.query_one("#status", Static)
        activity = self.query_one(RichLog)
        if kind == "problem":
            self.active_report = BenchmarkResult.model_validate(
                {key: value for key, value in event.items() if key != "type"}
            )
            self.settings = self.active_report.settings
            self.query_one("#seed", Input).value = str(self.settings.generator.seed)
            activity.write(f"Seed {self.settings.generator.seed} · {len(event['edges'])} edges")
        elif kind == "method_started":
            status.update(f"Running {METHOD_LABELS[event['method']]}…")
        elif kind == "progress" and "evaluation" in event:
            status.update(
                f"{METHOD_LABELS[event['method']]} · iteration {event['evaluation']} · "
                f"expected cut {event['expected_cut']:.2f}"
            )
        elif kind == "ibm_submitted":
            status.update(f"Waiting for {event['backend']} · job {event['job_id']}")
            activity.write(f"IBM Quantum submitted {event['job_id']} to {event['backend']}")
        elif kind == "method_finished":
            result = MethodResult.model_validate(event["result"])
            if self.active_report is not None:
                self.query_one(DataTable).add_row(*result_row(self.active_report, result))
            if result.message:
                activity.write(f"{METHOD_LABELS[result.method]} · {result.message}")

    def finish_run(self, report: BenchmarkResult | None, error: str = "") -> None:
        self.running = False
        self.query_one("#run", Button).disabled = False
        status = self.query_one("#status", Static)
        if report is None:
            status.update("Benchmark failed")
            self.query_one(RichLog).write(error)
            return
        self.report = report
        status.update(f"Benchmark finished · seed {report.settings.generator.seed}")
        self.query_one("#json", Button).disabled = False
        if self.has_class("narrow"):
            self.query_one(DataTable).scroll_visible()

    @on(Button.Pressed, "#yaml")
    def action_save_settings(self) -> None:
        try:
            settings = self.current_settings().resolved()
            Path("modus-settings.yaml").write_text(settings_yaml(settings), encoding="utf-8")
            self.query_one("#seed", Input).value = str(settings.generator.seed)
            self.notify("Saved modus-settings.yaml")
        except (OSError, ValueError) as exc:
            self.notify(str(exc), severity="error")

    @on(Button.Pressed, "#json")
    def action_save_results(self) -> None:
        if self.report is None:
            self.notify("Run a benchmark to export results.", severity="warning")
            return
        try:
            Path("modus-results.json").write_text(
                self.report.model_dump_json(indent=2) + "\n", encoding="utf-8"
            )
            self.notify("Saved modus-results.json")
        except OSError as exc:
            self.notify(str(exc), severity="error")
