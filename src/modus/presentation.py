"""Shared terminal comparison columns."""

from modus.benchmark import METHOD_LABELS, BenchmarkResult, MethodResult

RESULT_COLUMNS = ("Problem", "Method", "Best cut", "Mean cut", "Time (ms)", "Status")


def result_row(report: BenchmarkResult, result: MethodResult) -> tuple[str, ...]:
    status = result.status
    if result.status == "ok" and result.optimal:
        status = "optimal"
    if result.job_id:
        status = f"{status} · {result.job_id}"
    return (
        f"{report.problem_size} nodes / {len(report.edges)} edges",
        METHOD_LABELS[result.method],
        str(result.cut_size) if result.cut_size is not None else "—",
        f"{result.expected_cut:.2f}" if result.expected_cut is not None else "—",
        f"{result.elapsed_ms:.2f}",
        status,
    )
