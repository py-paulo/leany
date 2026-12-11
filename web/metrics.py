import time
from datetime import datetime

import psutil
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    GCCollector,
    Histogram,
    PlatformCollector,
    generate_latest,
)
from prometheus_client.metrics_core import CounterMetricFamily, GaugeMetricFamily

_STATUSES = ("pending", "running", "completed", "failed")


class ApplicationMetrics:
    def __init__(self):
        self.repository = None
        self.storage = "unknown"
        self.registry = CollectorRegistry()
        self.registry.register(ProcessUsageCollector())
        PlatformCollector(registry=self.registry)
        GCCollector(registry=self.registry)
        self.requests = Counter(
            "http_requests_total",
            "Requisições HTTP recebidas pela API.",
            ["method", "path", "status"],
            registry=self.registry,
        )
        self.latency = Histogram(
            "http_request_duration_seconds",
            "Duração das requisições HTTP, em segundos.",
            ["method", "path"],
            registry=self.registry,
        )
        self.registry.register(self)

    def bind(self, repository, storage: str) -> None:
        self.repository = repository
        self.storage = storage

    def observe(self, method: str, path: str, status: str, elapsed: float) -> None:
        self.requests.labels(method, path, status).inc()
        self.latency.labels(method, path).observe(elapsed)

    def render(self) -> bytes:
        return generate_latest(self.registry)

    def collect(self):
        available = self._available()
        up = GaugeMetricFamily(
            "application_up",
            "1 quando o banco de dados responde.",
            labels=["storage"],
        )
        up.add_metric([self.storage], 1 if available else 0)
        yield up
        if not available:
            return

        executions = self.repository.list_executions()
        counts = {status: 0 for status in _STATUSES}
        pages = records_found = records_stored = errors = 0
        duration_sum = 0.0
        duration_count = 0
        for execution in executions:
            status = execution.get("status") or "pending"
            counts[status] = counts.get(status, 0) + 1
            pages += int(execution.get("pages_processed") or 0)
            records_found += int(execution.get("records_found") or 0)
            records_stored += int(execution.get("records_stored") or 0)
            errors += len(execution.get("errors") or [])
            duration = _duration(execution.get("started_at"), execution.get("finished_at"))
            if duration is not None:
                duration_sum += duration
                duration_count += 1

        by_status = GaugeMetricFamily(
            "scraping_executions",
            "Execuções de scraping por status.",
            labels=["status"],
        )
        for status, count in counts.items():
            by_status.add_metric([status], count)
        yield by_status
        yield _gauge("scraping_pages_processed", "Páginas processadas nas execuções.", pages)
        yield _gauge("scraping_records_found", "Registros encontrados nas execuções.", records_found)
        yield _gauge("scraping_records_stored", "Registros gravados nas execuções.", records_stored)
        yield _gauge("scraping_errors", "Erros registrados nas execuções.", errors)
        yield _gauge("scraping_duration_seconds_sum", "Soma da duração das execuções concluídas, em segundos.", duration_sum)
        yield _gauge("scraping_duration_seconds_count", "Execuções com início e término.", duration_count)
        yield _gauge("quotes_stored", "Citações armazenadas.", len(self.repository.list_documents()))

    def _available(self) -> bool:
        if self.repository is None:
            return False
        try:
            return bool(self.repository.ping())
        except Exception:
            return False


class ProcessUsageCollector:
    def collect(self):
        try:
            process = psutil.Process()
            memory = process.memory_info()
            cpu = process.cpu_times()
        except (psutil.Error, OSError):
            return
        yield GaugeMetricFamily(
            "process_resident_memory_bytes",
            "Memória residente do processo, em bytes.",
            value=memory.rss,
        )
        yield GaugeMetricFamily(
            "process_virtual_memory_bytes",
            "Memória virtual do processo, em bytes.",
            value=memory.vms,
        )
        yield CounterMetricFamily(
            "process_cpu_seconds_total",
            "Tempo total de CPU do processo, em segundos.",
            value=cpu.user + cpu.system,
        )


metrics = ApplicationMetrics()


def bind(repository, storage: str) -> None:
    metrics.bind(repository, storage)


def render() -> bytes:
    return metrics.render()


def observe_request(request, response) -> None:
    started = request.environ.get("metrics_start")
    if started is None:
        return
    path = request.url_rule.rule if request.url_rule is not None else "unmatched"
    metrics.observe(request.method, path, str(response.status_code), time.perf_counter() - started)


def _gauge(name: str, documentation: str, value: float) -> GaugeMetricFamily:
    metric = GaugeMetricFamily(name, documentation)
    metric.add_metric([], value)
    return metric


def _duration(started, finished) -> float | None:
    if not started or not finished:
        return None
    seconds = (datetime.fromisoformat(finished) - datetime.fromisoformat(started)).total_seconds()
    return max(seconds, 0.0)


__all__ = ["CONTENT_TYPE_LATEST", "bind", "metrics", "observe_request", "render"]
