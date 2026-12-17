from typing import Any, Dict, List


def calculate_metrics(processes_or_result: Any, result: Any = None) -> Dict[str, Any]:
    if result is None and hasattr(processes_or_result, "processes"):
        res = processes_or_result
        procs = list(getattr(res, "processes", []) or [])
    else:
        procs = list(processes_or_result or [])
        res = result

    n = len(procs)
    if n == 0:
        return {
            "avg_waiting_time": 0.0,
            "avg_turnaround_time": 0.0,
            "avg_response_time": 0.0,
            "cpu_utilization": 0.0,
            "throughput": 0.0,
            "context_switches": getattr(res, "context_switches", 0) if res is not None else 0,
        }

    gantt = getattr(res, "gantt_chart", []) if res is not None else []
    gantt_end = max(
        (float(seg[2]) for seg in gantt if isinstance(seg, (tuple, list)) and len(seg) >= 3),
        default=0.0,
    )

    first_seen: Dict[str, float] = {}
    last_seen: Dict[str, float] = {}
    for seg in gantt or []:
        if isinstance(seg, (tuple, list)) and len(seg) >= 3:
            pid = str(seg[0])
            st = float(seg[1])
            et = float(seg[2])
            if pid not in first_seen or st < first_seen[pid]:
                first_seen[pid] = st
            if pid not in last_seen or et > last_seen[pid]:
                last_seen[pid] = et

    current_clock = 0.0
    for p in procs:
        pid = str(getattr(p, "pid", ""))
        arrival = float(getattr(p, "arrival_time", getattr(p, "arrival", 0)) or 0)
        burst = float(getattr(p, "burst_time", getattr(p, "burst", 0)) or 0)

        start = getattr(p, "start_time", None)
        if start is None or float(start) < 0:
            start = first_seen[pid] if pid in first_seen else max(arrival, current_clock)
        start = float(start)

        comp = getattr(p, "completion_time", None)
        if comp is None or float(comp) <= 0:
            comp = last_seen[pid] if pid in last_seen else (start + burst)
        comp = float(comp)
        current_clock = max(current_clock, comp)

        tat = getattr(p, "turnaround_time", None)
        if tat is None or float(tat) <= 0:
            tat = max(0.0, comp - arrival)

        wt = getattr(p, "waiting_time", None)
        if wt is None or float(wt) <= 0:
            wt = max(0.0, float(tat) - burst)

        rt = getattr(p, "response_time", None)
        if rt is None or float(rt) <= 0:
            rt = max(0.0, start - arrival)

        p.start_time = start
        p.completion_time = comp
        p.turnaround_time = tat
        p.waiting_time = wt
        p.response_time = rt

    total_time = float(getattr(res, "total_time", 0) or 0) if res is not None else 0.0
    if total_time <= 0:
        total_time = max(gantt_end, current_clock)

    busy_time = sum(float(getattr(p, "burst_time", getattr(p, "burst", 0)) or 0) for p in procs)
    cpu_utilization = (busy_time / total_time * 100.0) if total_time > 0 else 0.0
    throughput = (n / total_time) if total_time > 0 else 0.0
    ctx_switches = int(getattr(res, "context_switches", 0) or 0) if res is not None else 0

    return {
        "avg_waiting_time": round(sum(float(p.waiting_time) for p in procs) / n, 2),
        "avg_turnaround_time": round(sum(float(p.turnaround_time) for p in procs) / n, 2),
        "avg_response_time": round(sum(float(p.response_time) for p in procs) / n, 2),
        "cpu_utilization": round(cpu_utilization, 2),
        "throughput": round(throughput, 4),
        "context_switches": ctx_switches,
    }
