from collections import deque
from typing import List, Optional, Tuple
from src.models import Process, ScheduleResult


def round_robin(processes: List[Process], quantum: int) -> ScheduleResult:
    if quantum <= 0:
        raise ValueError("Quantum must be a positive integer.")

    procs = [
        Process(
            pid=p.pid,
            arrival_time=p.arrival_time,
            burst_time=p.burst_time,
            priority=p.priority,
        )
        for p in processes
    ]
    remaining = {p.pid: p.burst_time for p in procs}
    procs_by_arrival = sorted(procs, key=lambda p: (p.arrival_time, p.pid))

    time = 0
    idx = 0
    n = len(procs_by_arrival)
    ready: deque[Process] = deque()
    gantt: List[Tuple[str, int, int]] = []
    context_switches = 0
    last_pid: Optional[str] = None

    def enqueue_arrivals(up_to_time: int) -> None:
        nonlocal idx
        while idx < n and procs_by_arrival[idx].arrival_time <= up_to_time:
            ready.append(procs_by_arrival[idx])
            idx += 1

    enqueue_arrivals(0)

    while ready or idx < n:
        if not ready:
            next_arrival = procs_by_arrival[idx].arrival_time
            if gantt and gantt[-1][0] == "IDLE":
                gantt[-1] = ("IDLE", gantt[-1][1], next_arrival)
            else:
                gantt.append(("IDLE", time, next_arrival))
            time = next_arrival
            last_pid = None
            enqueue_arrivals(time)
            continue

        current = ready.popleft()
        if current.start_time is None:
            current.start_time = time
        if last_pid is not None and last_pid != current.pid:
            context_switches += 1

        run_for = min(quantum, remaining[current.pid])
        start_t = time
        end_t = time + run_for

        if gantt and gantt[-1][0] == current.pid and gantt[-1][1] == start_t:
            gantt[-1] = (current.pid, gantt[-1][1], end_t)
        else:
            gantt.append((current.pid, start_t, end_t))

        time = end_t
        remaining[current.pid] -= run_for
        last_pid = current.pid

        enqueue_arrivals(time)

        if remaining[current.pid] > 0:
            ready.append(current)
        else:
            current.completion_time = time

    return ScheduleResult(
        algorithm="Round Robin",
        processes=procs,
        gantt_chart=gantt,
        total_time=time,
        context_switches=context_switches,
    )


def priority_with_aging(
    processes: List[Process],
    aging_interval: int = 3,
    aging_step: int = 1,
    preemptive: bool = True,
) -> ScheduleResult:
    if aging_interval <= 0:
        raise ValueError("aging_interval must be a positive integer.")
    if aging_step < 0:
        raise ValueError("aging_step cannot be negative.")

    procs = [
        Process(
            pid=p.pid,
            arrival_time=p.arrival_time,
            burst_time=p.burst_time,
            priority=p.priority,
        )
        for p in processes
    ]
    remaining = {p.pid: p.burst_time for p in procs}
    effective_priority = {p.pid: p.priority for p in procs}
    wait_ticks = {p.pid: 0 for p in procs}
    completed = set()

    time = 0
    n = len(procs)
    gantt: List[Tuple[str, int, int]] = []
    context_switches = 0
    last_pid: Optional[str] = None
    running: Optional[Process] = None

    while len(completed) < n:
        arrived = [p for p in procs if p.arrival_time <= time and p.pid not in completed]

        if not arrived:
            future = [p.arrival_time for p in procs if p.pid not in completed]
            next_time = min(future)
            if gantt and gantt[-1][0] == "IDLE":
                gantt[-1] = ("IDLE", gantt[-1][1], next_time)
            else:
                gantt.append(("IDLE", time, next_time))
            time = next_time
            last_pid = None
            running = None
            continue

       
        best = min(
            arrived,
            key=lambda p: (effective_priority[p.pid], p.arrival_time, p.pid),
        )

        if running is None or running.pid in completed:
            chosen = best
        elif preemptive:
            chosen = best
        else:
            chosen = running

        if chosen.start_time is None:
            chosen.start_time = time
        if last_pid is not None and last_pid != chosen.pid:
            context_switches += 1

       
        start_t = time
        if gantt and gantt[-1][0] == chosen.pid and gantt[-1][2] == start_t:
            gantt[-1] = (chosen.pid, gantt[-1][1], start_t + 1)
        else:
            gantt.append((chosen.pid, start_t, start_t + 1))

        remaining[chosen.pid] -= 1
        time += 1
        last_pid = chosen.pid
        running = chosen

        if remaining[chosen.pid] == 0:
            chosen.completion_time = time
            completed.add(chosen.pid)
            running = None

        
        for p in arrived:
            if p.pid != chosen.pid and p.pid not in completed:
                wait_ticks[p.pid] += 1
                if wait_ticks[p.pid] % aging_interval == 0:
                    effective_priority[p.pid] = max(
                        0, effective_priority[p.pid] - aging_step
                    )

    return ScheduleResult(
        algorithm="Preemptive Priority with Aging" if preemptive else "Priority with Aging",
        processes=procs,
        gantt_chart=gantt,
        total_time=time,
        context_switches=context_switches,
    )