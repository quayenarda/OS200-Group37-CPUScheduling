
import unittest

from src.models import Process
from src.module3_mlfq import mlfq_scheduling


class TestMLFQScheduling(unittest.TestCase):

    def test_single_process_completes_successfully(self):
        process = Process("P1", 0, 5)
        result = mlfq_scheduling([process])

        self.assertEqual(result.algorithm, "MLFQ")
        self.assertEqual(result.processes[0].remaining_time, 0)
        self.assertEqual(result.processes[0].completion_time, 5)

    def test_empty_process_list_returns_empty_schedule(self):
        result = mlfq_scheduling([])

        self.assertEqual(result.processes, [])
        self.assertEqual(result.gantt_chart, [])
        self.assertEqual(result.total_time, 0)
        self.assertEqual(result.context_switches, 0)

    def test_multiple_processes_are_scheduled(self):
        processes = [
            Process("P1", 0, 5),
            Process("P2", 1, 3),
        ]

        result = mlfq_scheduling(processes)

        completion_times = {
            p.pid: p.completion_time for p in result.processes
        }

        self.assertEqual(completion_times, {
            "P1": 9,
            "P2": 11
        })

        self.assertTrue(
            all(p.remaining_time == 0 for p in result.processes)
        )

        self.assertEqual(result.total_time, 11)

    def test_completion_times_and_gantt_chart_are_correct(self):
        processes = [
            Process("P1", 0, 5),
            Process("P2", 1, 3),
        ]

        result = mlfq_scheduling(processes)

        self.assertEqual(result.gantt_chart, [
            ("P1", 0, 2),
            ("CS", 2, 3),
            ("P2", 3, 5),
            ("CS", 5, 6),
            ("P1", 6, 9),
            ("CS", 9, 10),
            ("P2", 10, 11),
        ])

        self.assertEqual(result.total_time, 11)

    def test_higher_priority_process_preempts_lower_priority_process(self):
        processes = [
            Process("P1", 0, 8),
            Process("P2", 4, 1),
        ]

        result = mlfq_scheduling(processes)

        completion_times = {
            p.pid: p.completion_time for p in result.processes
        }

        self.assertEqual(completion_times, {
            "P1": 11,
            "P2": 6
        })

        self.assertEqual(result.gantt_chart, [
            ("P1", 0, 4),
            ("CS", 4, 5),
            ("P2", 5, 6),
            ("CS", 6, 7),
            ("P1", 7, 11),
        ])

    def test_context_switch_cost_can_be_changed(self):
        processes = [
            Process("P1", 0, 1),
            Process("P2", 0, 1),
        ]

        result = mlfq_scheduling(
            processes,
            context_switch_cost=2
        )

        self.assertEqual(result.total_time, 4)
        self.assertEqual(result.context_switches, 1)

        self.assertEqual(result.gantt_chart, [
            ("P1", 0, 1),
            ("CS", 1, 3),
            ("P2", 3, 4),
        ])

    def test_zero_context_switch_cost(self):
        processes = [
            Process("P1", 0, 1),
            Process("P2", 0, 1),
        ]

        result = mlfq_scheduling(
            processes,
            context_switch_cost=0
        )

        self.assertEqual(result.total_time, 2)
        self.assertEqual(result.context_switches, 1)

    def test_negative_context_switch_cost_is_rejected(self):
        processes = [Process("P1", 0, 2)]

        with self.assertRaises(ValueError):
            mlfq_scheduling(
                processes,
                context_switch_cost=-1
            )

    def test_zero_first_time_quantum_is_rejected(self):
        processes = [Process("P1", 0, 5)]

        with self.assertRaises(ValueError):
            mlfq_scheduling(processes, quantum1=0)

    def test_zero_second_time_quantum_is_rejected(self):
        processes = [Process("P1", 0, 5)]

        with self.assertRaises(ValueError):
            mlfq_scheduling(processes, quantum2=0)

    def test_negative_arrival_time_is_rejected(self):
        processes = [Process("P1", -1, 5)]

        with self.assertRaises(ValueError):
            mlfq_scheduling(processes)

    def test_zero_burst_time_is_rejected(self):
        processes = [Process("P1", 0, 0)]

        with self.assertRaises(ValueError):
            mlfq_scheduling(processes)

    def test_duplicate_process_ids_are_rejected(self):
        processes = [
            Process("P1", 0, 5),
            Process("P1", 1, 3),
        ]

        with self.assertRaises(ValueError):
            mlfq_scheduling(processes)

    def test_original_process_objects_are_not_modified(self):
        process = Process("P1", 0, 5)

        mlfq_scheduling([process])

        self.assertEqual(process.remaining_time, 5)
        self.assertEqual(process.completion_time, 0)
        self.assertEqual(process.start_time, -1)

    def test_cpu_idle_before_first_process_arrives(self):
        processes = [
            Process("P1", 3, 2)
        ]

        result = mlfq_scheduling(processes)

        self.assertEqual(result.gantt_chart, [
            ("IDLE", 0, 3),
            ("P1", 3, 5),
        ])

        self.assertEqual(result.total_time, 5)
        self.assertEqual(result.context_switches, 0)

    def test_cpu_idle_between_process_arrivals(self):
        processes = [
            Process("P1", 0, 1),
            Process("P2", 5, 1),
        ]

        result = mlfq_scheduling(processes)

        self.assertEqual(result.gantt_chart, [
            ("P1", 0, 1),
            ("IDLE", 1, 5),
            ("P2", 5, 6),
        ])

        self.assertEqual(result.total_time, 6)
        self.assertEqual(result.context_switches, 0)

    def test_process_is_demoted_from_queue0_to_queue1(self):
        processes = [
            Process("P1", 0, 5),
            Process("P2", 2, 1),
        ]

        result = mlfq_scheduling(
            processes,
            quantum1=2,
            quantum2=4,
            context_switch_cost=0
        )

        self.assertEqual(result.gantt_chart, [
            ("P1", 0, 2),
            ("P2", 2, 3),
            ("P1", 3, 6),
        ])

        self.assertEqual(result.processes[0].completion_time, 6)
        self.assertEqual(result.processes[1].completion_time, 3)

    def test_process_is_demoted_from_queue1_to_queue2(self):
        processes = [
            Process("P1", 0, 9),
            Process("P2", 6, 1),
        ]

        result = mlfq_scheduling(
            processes,
            quantum1=2,
            quantum2=4,
            context_switch_cost=0
        )

        self.assertEqual(result.gantt_chart, [
            ("P1", 0, 6),
            ("P2", 6, 7),
            ("P1", 7, 10),
        ])

        self.assertEqual(result.processes[0].completion_time, 10)
        self.assertEqual(result.processes[1].completion_time, 7)

    def test_higher_priority_arrival_during_context_switch(self):
        processes = [
            Process("P1", 0, 6),
            Process("P2", 2, 1),
            Process("P3", 6, 1),
        ]

        result = mlfq_scheduling(
            processes,
            quantum1=2,
            quantum2=4,
            context_switch_cost=2
        )

        self.assertEqual(result.gantt_chart, [
            ("P1", 0, 2),
            ("CS", 2, 4),
            ("P2", 4, 5),
            ("CS", 5, 9),
            ("P3", 9, 10),
            ("CS", 10, 12),
            ("P1", 12, 16),
        ])

        self.assertEqual(result.total_time, 16)
        self.assertEqual(result.context_switches, 3)

    def test_remaining_quantum_is_preserved_after_preemption(self):
        processes = [
            Process("P1", 0, 12),
            Process("P2", 6, 1),
            Process("P3", 2, 3),
        ]

        result = mlfq_scheduling(
            processes,
            quantum1=2,
            quantum2=4,
            context_switch_cost=0
        )

        self.assertEqual(result.gantt_chart, [
            ("P1", 0, 2),
            ("P3", 2, 4),
            ("P1", 4, 6),
            ("P2", 6, 7),
            ("P1", 7, 9),
            ("P3", 9, 10),
            ("P1", 10, 16),
        ])

        self.assertEqual(result.total_time, 16)

        completion_times = {
            p.pid: p.completion_time for p in result.processes
        }

        self.assertEqual(completion_times, {
            "P1": 16,
            "P2": 7,
            "P3": 10
        })


if __name__ == "__main__":
    unittest.main()
