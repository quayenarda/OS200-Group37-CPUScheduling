# Module 1 - CPU Scheduling Simulator
# Author: QueenAcheampong
# Algorithms: FCFS, SJF (Non-Preemptive), SRTF (Preemptive)

class Process:
    def __init__(self, pid, arrival, burst):
        self.pid = pid
        self.arrival = arrival
        self.burst = burst
        self.remaining = burst
        self.completion = 0
        self.turnaround = 0
        self.waiting = 0

def print_results(name, processes, gantt):
    print(f"\n=== {name} ===")
    print("Gantt: " + " | ".join([f"{pid} [{s}-{e}]" for pid, s, e in gantt]))
    print("PID | Arrival | Burst | Completion | Turnaround | Waiting")
    total_wt = total_tat = 0
    for p in sorted(processes, key=lambda x: x.pid):
        print(f"{p.pid} | {p.arrival} | {p.burst} | {p.completion} | {p.turnaround} | {p.waiting}")
        total_wt += p.waiting
        total_tat += p.turnaround
    print(f"Avg Waiting: {total_wt/len(processes):.2f} | Avg Turnaround: {total_tat/len(processes):.2f}")
    return total_wt/len(processes)

def fcfs(processes):
    procs = sorted([Process(p.pid, p.arrival, p.burst) for p in processes], key=lambda x: x.arrival)
    time, gantt = 0, []
    for p in procs:
        if time < p.arrival: time = p.arrival
        start = time; time += p.burst
        p.completion = time; p.turnaround = time - p.arrival; p.waiting = p.turnaround - p.burst
        gantt.append((p.pid, start, time))
    return print_results("FCFS", procs, gantt)

def sjf(processes):
    procs = [Process(p.pid, p.arrival, p.burst) for p in processes]
    done, time, gantt = [], 0, []
    while len(done) < len(procs):
        ready = [p for p in procs if p.arrival <= time and p not in done]
        if not ready: time += 1; continue
        p = min(ready, key=lambda x: (x.burst, x.arrival))
        start = time; time += p.burst
        p.completion = time; p.turnaround = time - p.arrival; p.waiting = p.turnaround - p.burst
        gantt.append((p.pid, start, time)); done.append(p)
    return print_results("SJF", procs, gantt)

def srtf(processes):
    procs = [Process(p.pid, p.arrival, p.burst) for p in processes]
    time, completed, gantt = 0, 0, []
    current, start = None, 0
    while completed < len(procs):
        ready = [p for p in procs if p.arrival <= time and p.remaining > 0]
        if not ready: time += 1; continue
        p = min(ready, key=lambda x: (x.remaining, x.arrival))
        if current != p.pid:
            if current is not None: gantt.append((current, start, time))
            current, start = p.pid, time
        p.remaining -= 1; time += 1
        if p.remaining == 0:
            completed += 1; p.completion = time; p.turnaround = time - p.arrival; p.waiting = p.turnaround - p.burst
    gantt.append((current, start, time))
    return print_results("SRTF", procs, gantt)

if __name__ == "__main__":
    # Test data for demo video
    test = [Process("P1", 0, 8), Process("P2", 1, 4), Process("P3", 2, 9), Process("P4", 3, 5)]
    a = fcfs(test); b = sjf(test); c = srtf(test)
    print("\n=== COMPARISON ===")
    print(f"FCFS Avg Waiting: {a:.2f} | SJF: {b:.2f} | SRTF: {c:.2f}")
    print("Best for this input: SRTF (lowest waiting time)")



