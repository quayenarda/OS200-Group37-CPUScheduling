
"""
Module 3: Multilevel Feedback Queue (MLFQ)
Owner: Kyei Okyere Darko Gustav

Three-level MLFQ scheduling with:
- Round Robin in Queue 0 and Queue 1
- FCFS in Queue 2
- Higher-priority preemption
- Configurable context-switch overhead
"""

from collections import deque
from copy import deepcopy

from src.models import ScheduleResult


def mlfq_scheduling(
    processes,
    quantum1=2,
    quantum2=4,
    context_switch_cost=1
):
    """Run a three-level MLFQ scheduling simulation."""

    if quantum1 <= 0 or quantum2 <= 0:
        raise ValueError("Time quanta must be positive.")

    if context_switch_cost < 0:
        raise ValueError("Context-switch cost cannot be negative.")

    if any(p.arrival_time < 0 or p.burst_time <= 0 for p in processes):
        raise ValueError(
            "Arrival times must be non-negative and burst times positive."
        )

    if len({p.pid for p in processes}) != len(processes):
        raise ValueError("Process IDs must be unique.")

    procs = deepcopy(processes)

    if not procs:
        return ScheduleResult(
            algorithm="MLFQ",
            processes=[],
            gantt_chart=[],
            total_time=0,
            context_switches=0
        )

    queues = [deque(), deque(), deque()]

    arrivals = sorted(
        procs,
        key=lambda p: (p.arrival_time, p.pid)
    )

    arrival_index = 0
    current_time = 0
    completed = 0
    context_switches = 0

    last_process = None
    running = None
    running_level = None

    levels = {p.pid: 0 for p in procs}

    quantum_left = {
        p.pid: quantum1 for p in procs
    }

    gantt_chart = []

    def add_arrivals():
        nonlocal arrival_index

        while (
            arrival_index < len(arrivals)
            and arrivals[arrival_index].arrival_time <= current_time
        ):
            process = arrivals[arrival_index]
            queues[0].append(process)
            arrival_index += 1

    def highest_priority_queue():
        for level in range(3):
            if queues[level]:
                return level
        return None

    def record_segment(name, start, end):
        if start == end:
            return

        # Combine consecutive execution by the same process.
        if (
            gantt_chart
            and gantt_chart[-1][0] == name
            and gantt_chart[-1][2] == start
        ):
            previous = gantt_chart[-1]
            gantt_chart[-1] = (name, previous[1], end)
        else:
            gantt_chart.append((name, start, end))

    add_arrivals()

    while completed < len(procs):

        add_arrivals()

        # Interrupt a running process if a higher-priority
        # queue has received a process.
        if running is not None:
            higher_queue_waiting = any(
                queues[level]
                for level in range(running_level)
            )

            if higher_queue_waiting:
                queues[running_level].appendleft(running)
                running = None
                running_level = None

        # Select a process if the CPU is free.
        if running is None:

            level = highest_priority_queue()

            # If all queues are empty, move to the next arrival.
            if level is None:

                if arrival_index < len(arrivals):
                    next_arrival = arrivals[arrival_index].arrival_time

                    record_segment(
                        "IDLE",
                        current_time,
                        next_arrival
                    )

                    current_time = next_arrival
                    last_process = None
                    add_arrivals()
                    continue

                break

            process = queues[level].popleft()

            # Add context-switch overhead when changing processes.
            if (
                last_process is not None
                and last_process != process.pid
            ):

                switch_start = current_time
                current_time += context_switch_cost

                record_segment(
                    "CS",
                    switch_start,
                    current_time
                )

                add_arrivals()

                # A higher-priority process may arrive during
                # the context-switch period.
                higher_queue_waiting = any(
                    queues[q] for q in range(level)
                )

                if higher_queue_waiting:
                    queues[level].appendleft(process)
                    continue

                context_switches += 1

            running = process
            running_level = level

            if running.start_time == -1:
                running.start_time = current_time

        # Execute the selected process for one time unit.
        execution_start = current_time
        current_time += 1

        running.remaining_time -= 1
        quantum_left[running.pid] -= 1

        record_segment(
            running.pid,
            execution_start,
            current_time
        )

        last_process = running.pid

        add_arrivals()

        # Process has completed.
        if running.remaining_time == 0:
            running.completion_time = current_time
            completed += 1

            running = None
            running_level = None

        # Time quantum has expired: demote the process.
        elif quantum_left[running.pid] == 0:

            if running_level == 0:
                levels[running.pid] = 1
                quantum_left[running.pid] = quantum2
                queues[1].append(running)

            elif running_level == 1:
                levels[running.pid] = 2
                quantum_left[running.pid] = running.remaining_time
                queues[2].append(running)

            else:
                # Queue 2 uses FCFS and has no fixed quantum.
                quantum_left[running.pid] = running.remaining_time
                queues[2].appendleft(running)

            running = None
            running_level = None

    return ScheduleResult(
        algorithm="MLFQ",
        processes=procs,
        gantt_chart=gantt_chart,
        total_time=current_time,
        context_switches=context_switches
    )
