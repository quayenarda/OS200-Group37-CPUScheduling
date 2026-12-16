import unittest
from src.models import Process
from src.module2_rr_priority import round_robin, priority_with_aging


class TestModule2RRAndPriorityAging(unittest.TestCase):
    def test_round_robin_basic(self):
        procs = [
            Process(pid="P1", arrival_time=0, burst_time=5, priority=2),
            Process(pid="P2", arrival_time=0, burst_time=3, priority=1),
            Process(pid="P3", arrival_time=0, burst_time=1, priority=3),
        ]
        result = round_robin(procs, quantum=2)
        self.assertEqual(result.total_time, 9)

    def test_priority_aging_runs_processes(self):
        procs = [
            Process(pid="P1", arrival_time=0, burst_time=4, priority=10),
            Process(pid="P2", arrival_time=1, burst_time=3, priority=1),
        ]
        result = priority_with_aging(procs, aging_interval=2, aging_step=5, preemptive=True)
        ran_pids = {label for label, _, _ in result.gantt_chart if label != "IDLE"}
        self.assertEqual(ran_pids, {"P1", "P2"})


if __name__ == "__main__":
    unittest.main()