
import csv
import inspect
import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = Path(__file__).resolve().parent

for p in (str(ROOT_DIR), str(SRC_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from models import Process, ScheduleResult  # noqa: E402
from metrics import calculate_metrics  # noqa: E402
from module1 import fcfs, sjf, srtf  # noqa: E402
from module2_rr_priority import round_robin, priority_with_aging  # noqa: E402
from module3_mlfq import mlfq_scheduling  # noqa: E402


class _Module1ProcessAdapter:
    def __init__(self, p: Process) -> None:
        self._p = p
        self.pid = p.pid
        self.arrival = p.arrival_time
        self.burst = p.burst_time
        self.priority = getattr(p, "priority", 1)
        self.start_time = getattr(p, "start_time", -1)
        self.completion_time = getattr(p, "completion_time", 0)
        self.waiting_time = getattr(p, "waiting_time", 0)
        self.turnaround_time = getattr(p, "turnaround_time", 0)
        self.response_time = getattr(p, "response_time", 0)
        self.remaining_time = getattr(p, "remaining_time", p.burst_time)

    def sync_back(self) -> Process:
        self._p.start_time = self.start_time
        self._p.completion_time = self.completion_time
        self._p.waiting_time = self.waiting_time
        self._p.turnaround_time = self.turnaround_time
        self._p.response_time = self.response_time
        self._p.remaining_time = self.remaining_time
        return self._p


def _run_module1_alg(fn: Any, procs: List[Process]) -> Any:
    adapters = [_Module1ProcessAdapter(p) for p in procs]
    raw = fn(adapters)
    for a in adapters:
        a.sync_back()
    if isinstance(raw, (tuple, list)) and len(raw) > 0 and isinstance(raw[0], list):
        synced_procs = [
            item.sync_back() if isinstance(item, _Module1ProcessAdapter) else item
            for item in raw[0]
        ]
        rest = list(raw[1:])
        return tuple([synced_procs] + rest)
    return raw


def load_processes_from_file(file_path: Path) -> List[Process]:
    suffix = file_path.suffix.lower()
    raw_items: List[Dict[str, Any]] = []

    if suffix == ".json":
        data = json.loads(file_path.read_text(encoding="utf-8"))
        raw_items = data["processes"] if isinstance(data, dict) and "processes" in data else data
    elif suffix == ".csv":
        with file_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            raw_items = list(reader)
    else:
        raise ValueError(f"Unsupported file format: {suffix}. Use .csv or .json.")

    processes: List[Process] = []
    for idx, item in enumerate(raw_items, start=1):
        pid = str(item.get("pid") or item.get("id") or f"P{idx}").strip()
        arrival = int(item.get("arrival_time", item.get("arrival", 0)))
        burst = int(item.get("burst_time", item.get("burst", 1)))
        priority_raw = item.get("priority", 1)
        priority = int(priority_raw) if priority_raw not in (None, "") else 1
        processes.append(
            Process(
                pid=pid,
                arrival_time=arrival,
                burst_time=burst,
                priority=priority,
            )
        )
    return processes


def sample_processes() -> List[Process]:
    return [
        Process(pid="P1", arrival_time=0, burst_time=6, priority=2),
        Process(pid="P2", arrival_time=1, burst_time=4, priority=1),
        Process(pid="P3", arrival_time=2, burst_time=2, priority=3),
        Process(pid="P4", arrival_time=4, burst_time=5, priority=2),
    ]


def _normalize_result(name: str, raw: Any, processes: List[Process]) -> ScheduleResult:
    if isinstance(raw, ScheduleResult):
        raw.algorithm = name
        return raw

    if isinstance(raw, (tuple, list)):
        procs = raw[0] if len(raw) > 0 and isinstance(raw[0], list) else processes
        gantt = raw[1] if len(raw) > 1 and isinstance(raw[1], list) else []
        cs = raw[2] if len(raw) > 2 and isinstance(raw[2], int) else 0
        total_t = max((seg[2] for seg in gantt if len(seg) >= 3), default=0)
        return ScheduleResult(
            algorithm=name,
            processes=procs,
            gantt_chart=gantt,
            total_time=total_t,
            context_switches=cs,
        )

    return ScheduleResult(algorithm=name, processes=processes, gantt_chart=[], total_time=0)


def _call_priority_with_aging(procs: List[Process], aging_interval: int) -> Any:
    sig = inspect.signature(priority_with_aging)
    kwargs: Dict[str, Any] = {}
    for param_name in ("aging_interval", "aging_step", "aging_rate", "age_after"):
        if param_name in sig.parameters:
            kwargs[param_name] = aging_interval
            break
    return priority_with_aging(procs, **kwargs)


def _accepts_result() -> bool:
    params = list(inspect.signature(calculate_metrics).parameters.values())
    return len(params) == 1


def run_all_algorithms(
    base_processes: List[Process],
    rr_quantum: int = 2,
    q1: int = 2,
    q2: int = 4,
    cs_cost: int = 1,
    aging_interval: int = 3,
) -> Dict[str, Dict[str, Any]]:
    runners = {
        "FCFS": lambda p: _run_module1_alg(fcfs, p),
        "SJF": lambda p: _run_module1_alg(sjf, p),
        "SRTF": lambda p: _run_module1_alg(srtf, p),
        f"RR (q={rr_quantum})": lambda p: round_robin(p, quantum=rr_quantum),
        "Priority+Aging": lambda p: _call_priority_with_aging(p, aging_interval),
        f"MLFQ ({q1},{q2},cs={cs_cost})": lambda p: mlfq_scheduling(
            p, quantum1=q1, quantum2=q2, context_switch_cost=cs_cost
        ),
    }

    summary: Dict[str, Dict[str, Any]] = {}
    for label, fn in runners.items():
        cloned = deepcopy(base_processes)
        raw_res = fn(cloned)
        res = _normalize_result(label, raw_res, cloned)
        metrics = calculate_metrics(res) if _accepts_result() else calculate_metrics(res.processes, res)
        summary[label] = {
            "result": res,
            "metrics": metrics if isinstance(metrics, dict) else {},
        }
    return summary


def print_comparison_table(summary: Dict[str, Dict[str, Any]]) -> None:
    print("\n" + "=" * 96)
    print(f"{'Algorithm':<22} | {'Avg Wait':>9} | {'Avg TAT':>9} | {'Avg Resp':>9} | {'CPU %':>7} | {'Ctx Sw':>7}")
    print("-" * 96)
    for alg, data in summary.items():
        m = data["metrics"]
        wait = m.get("avg_waiting_time", m.get("avg_wait", "-"))
        tat = m.get("avg_turnaround_time", m.get("avg_tat", "-"))
        resp = m.get("avg_response_time", m.get("avg_resp", "-"))
        cpu = m.get("cpu_utilisation", m.get("cpu_utilization", "-"))
        cs = m.get("context_switches", getattr(data["result"], "context_switches", "-"))
        print(f"{alg:<22} | {str(wait):>9} | {str(tat):>9} | {str(resp):>9} | {str(cpu):>7} | {str(cs):>7}")
    print("=" * 96 + "\n")


def show_charts(summary: Dict[str, Dict[str, Any]]) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed. Run: py -m pip install matplotlib")
        return

    labels = list(summary.keys())
    waits = [float(summary[k]["metrics"].get("avg_waiting_time", 0.0)) for k in labels]
    tats = [float(summary[k]["metrics"].get("avg_turnaround_time", 0.0)) for k in labels]

    fig, (ax_bar, ax_gantt) = plt.subplots(2, 1, figsize=(10, 7))

    x = range(len(labels))
    width = 0.36
    ax_bar.bar([i - width / 2 for i in x], waits, width=width, label="Avg Waiting Time")
    ax_bar.bar([i + width / 2 for i in x], tats, width=width, label="Avg Turnaround Time")
    ax_bar.set_xticks(list(x))
    ax_bar.set_xticklabels(labels, rotation=15, ha="right")
    ax_bar.set_ylabel("Time Units")
    ax_bar.set_title("CPU Scheduling Metrics Comparison")
    ax_bar.legend()
    ax_bar.grid(axis="y", linestyle="--", alpha=0.4)

    for idx, alg in enumerate(labels):
        gantt = summary[alg]["result"].gantt_chart
        for seg in gantt:
            if len(seg) >= 3:
                pid, start_t, end_t = seg[0], seg[1], seg[2]
                ax_gantt.barh(idx, end_t - start_t, left=start_t, height=0.55)
                if end_t - start_t >= 0.8:
                    ax_gantt.text(
                        start_t + (end_t - start_t) / 2,
                        idx,
                        str(pid),
                        va="center",
                        ha="center",
                        fontsize=8,
                        color="white",
                    )

    ax_gantt.set_yticks(list(x))
    ax_gantt.set_yticklabels(labels)
    ax_gantt.set_xlabel("Time")
    ax_gantt.set_title("Gantt Execution Timelines")
    ax_gantt.grid(axis="x", linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.show()


def prompt_int(prompt_text: str, default: int) -> int:
    raw = input(f"{prompt_text} [{default}]: ").strip()
    if not raw:
        return default
    return int(raw)


def main() -> None:
    data_dir = ROOT_DIR / "data"
    files = sorted(list(data_dir.glob("*.csv")) + list(data_dir.glob("*.json"))) if data_dir.exists() else []

    print("=== OS200 Group 37: CPU Scheduling Simulator ===")
    if files:
        print("Available test files in data/:")
        for i, f in enumerate(files, start=1):
            print(f"  {i}. {f.name}")
        choice = input("Select file number (or press Enter for built-in sample): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(files):
            processes = load_processes_from_file(files[int(choice) - 1])
        else:
            processes = sample_processes()
    else:
        print("No CSV/JSON files found in data/. Using built-in sample processes.")
        processes = sample_processes()

    rr_quantum = 2
    q1 = 2
    q2 = 4
    cs_cost = 1
    aging_interval = 3

    while True:
        summary = run_all_algorithms(
            processes,
            rr_quantum=rr_quantum,
            q1=q1,
            q2=q2,
            cs_cost=cs_cost,
            aging_interval=aging_interval,
        )
        print_comparison_table(summary)

        action = input(
            "[Enter] Show charts | [p] Change parameters (quantum/MLFQ/CS) | [q] Quit: "
        ).strip().lower()

        if action == "q":
            break
        elif action == "p":
            rr_quantum = prompt_int("Round Robin time quantum", rr_quantum)
            q1 = prompt_int("MLFQ Queue 1 quantum", q1)
            q2 = prompt_int("MLFQ Queue 2 quantum", q2)
            cs_cost = prompt_int("Context-switch cost", cs_cost)
            aging_interval = prompt_int("Priority aging interval", aging_interval)
        else:
            show_charts(summary)


if __name__ == "__main__":
    main()
