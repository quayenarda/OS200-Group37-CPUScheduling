from typing import Dict
from src.models import ScheduleResult


def calculate_metrics(result: ScheduleResult) -> Dict[str, float]:
    procs = result.processes
    n = len(procs)
    if n == 0:
        return {}

    for p in procs:
        p.turnaround_time = p.completion_time - p.arrival_time
        p.waiting_time = p.turnaround_time - p.burst_time
        p.response_time = p.start_time - p.arrival_time

    busy_time = sum(p.burst_time for p in procs)
    cpu_utilization = (busy_time / result.total_time * 100) if result.total_time > 0 else 0.0
    throughput = (n / result.total_time) if result.total_time > 0 else 0.0

    return {
        "avg_waiting_time": round(sum(p.waiting_time for p in procs) / n, 2),
        "avg_turnaround_time": round(sum(p.turnaround_time for p in procs) / n, 2),
        "avg_response_time": round(sum(p.response_time for p in procs) / n, 2),
        "cpu_utilization": round(cpu_utilization, 2),
        "throughput": round(throughput, 4),
        "context_switches": result.context_switches,
    }