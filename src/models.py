from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class Process:
    pid: str
    arrival_time: int
    burst_time: int
    priority: int = 0  
    remaining_time: int = field(init=False)
    start_time: int = -1
    completion_time: int = 0
    waiting_time: int = 0
    turnaround_time: int = 0
    response_time: int = 0

    def __post_init__(self):
        self.remaining_time = self.burst_time


@dataclass
class ScheduleResult:
    algorithm: str
    processes: List[Process]
    gantt_chart: List[Tuple[str, int, int]]  
    total_time: int
    context_switches: int = 0