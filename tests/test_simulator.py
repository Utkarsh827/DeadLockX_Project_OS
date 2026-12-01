"""Behavioral regression coverage for the unchanged simulation and persistence layer.

Every test owns a temporary database. The bundled demonstration database is
never opened or changed by this suite.
"""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from core.recovery import choose_victim, release_process
from core.simulator import Simulator
from database.history import HistoryStore


class SimulatorRegressionTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.path = Path(self.directory.name) / 'events.db'
        self.history = HistoryStore(self.path)
        self.sim = Simulator(self.history)

    def tearDown(self):
        self.history.close()
        self.directory.cleanup()

    def assert_conserved(self):
        for resource, total in enumerate(self.sim.total):
            allocated = sum(p['allocation'][resource] for p in self.sim.processes)
            self.assertEqual(self.sim.available[resource] + allocated, total)
            self.assertGreaterEqual(self.sim.available[resource], 0)

    def empty_scenario(self):
        self.sim.processes = []
        self.sim.available = self.sim.total[:]
        self.sim.next_pid = 0

    def test_initial_sample_and_safety_results_are_preserved(self):
        self.assertEqual(self.sim.resource_names, ['CPU', 'Memory', 'Printer'])
        self.assertEqual(self.sim.total, [3, 10, 2])
        self.assertEqual(self.sim.available, [1, 5, 1])
        self.assertEqual([p['name'] for p in self.sim.processes], ['Browser', 'Compiler', 'Editor'])
        self.assertEqual(self.sim.safety()['sequence'], [0, 1, 2])
        self.assertTrue(self.sim.safety()['safe'])
        self.assertFalse(self.sim.detection()['deadlock'])
        self.assertEqual(self.history.count('SYSTEM'), 1)
        self.assert_conserved()

    def test_add_process_preserves_fields_and_consumes_available_resources(self):
        allocation, maximum = [0, 1, 0], [1, 2, 1]
        process = self.sim.add_process('New Task', allocation, maximum, priority=4)
        self.assertEqual(process['pid'], 3)
        self.assertEqual(process['state'], 'Ready')
        self.assertEqual(process['priority'], 4)
        self.assertEqual(process['request'], [0, 0, 0])
        self.assertEqual(self.sim.available, [1, 4, 1])
        allocation[1] = 99
        maximum[1] = 99
        self.assertEqual(process['allocation'], [0, 1, 0])
        self.assertEqual(process['maximum'], [1, 2, 1])
        self.assertEqual(self.history.count('PROCESS'), 1)
        self.assert_conserved()

    def test_invalid_process_creation_is_atomic(self):
        invalid = [
            ([-1, 0, 0], [1, 1, 1]),
            ([0, 1], [1, 1, 1]),
            ([1, 2, 0], [0, 2, 0]),
            ([0, 0, 0], [4, 1, 1]),
            ([2, 0, 0], [2, 1, 1]),
        ]
        before = deepcopy((self.sim.processes, self.sim.available, self.sim.next_pid))
        for allocation, maximum in invalid:
            with self.subTest(allocation=allocation, maximum=maximum):
                with self.assertRaises(ValueError):
                    self.sim.add_process('Invalid', allocation, maximum)
                self.assertEqual((self.sim.processes, self.sim.available, self.sim.next_pid), before)
        self.assertEqual(self.history.count('PROCESS'), 0)

    def test_safe_request_updates_allocation_state_and_history(self):
        result = self.sim.request_resources(0, [1, 0, 0])
        self.assertTrue(result['granted'])
        self.assertEqual(self.sim.processes[0]['allocation'], [2, 2, 0])
        self.assertEqual(self.sim.processes[0]['request'], [0, 0, 0])
        self.assertEqual(self.sim.processes[0]['state'], 'Running')
        self.assertEqual(self.sim.available, [0, 5, 1])
        self.assertEqual(self.history.count('GRANT'), 1)
        self.assert_conserved()

    def test_excessive_request_is_recorded_without_allocating_resources(self):
        before_available = self.sim.available[:]
        before_allocation = self.sim.processes[0]['allocation'][:]
        result = self.sim.request_resources(0, [2, 0, 0])
        self.assertFalse(result['granted'])
        self.assertIn('remaining declared maximum', result['reason'])
        self.assertEqual(self.sim.available, before_available)
        self.assertEqual(self.sim.processes[0]['allocation'], before_allocation)
        self.assertEqual(self.sim.processes[0]['request'], [2, 0, 0])
        self.assertEqual(self.sim.processes[0]['state'], 'Waiting')
        self.assertEqual(self.history.count('DENY'), 1)
        self.assert_conserved()

    def test_request_that_would_be_unsafe_is_not_committed(self):
        self.empty_scenario()
        self.sim.add_process('A', [1, 0, 0], [3, 0, 0])
        self.sim.add_process('B', [1, 0, 0], [2, 0, 0])
        self.assertTrue(self.sim.safety()['safe'])
        result = self.sim.request_resources(0, [1, 0, 0])
        self.assertFalse(result['granted'])
        self.assertIn('unsafe state', result['reason'])
        self.assertEqual(self.sim.available, [1, 10, 2])
        self.assertEqual(self.sim.processes[0]['allocation'], [1, 0, 0])
        self.assert_conserved()

    def test_completion_releases_resources_and_excludes_process_from_matrices(self):
        self.sim.complete_process(1)
        process = self.sim.processes[1]
        self.assertEqual(process['state'], 'Completed')
        self.assertEqual(process['allocation'], [0, 0, 0])
        self.assertEqual(process['request'], [0, 0, 0])
        self.assertEqual(self.sim.available, [2, 6, 2])
        self.assertEqual([p['pid'] for p in self.sim.matrices()[3]], [0, 2])
        self.assertEqual(self.history.count('COMPLETE'), 1)
        self.assert_conserved()

    def test_detection_request_changes_request_state_without_allocating(self):
        before = deepcopy((self.sim.available, [p['allocation'] for p in self.sim.processes]))
        self.sim.set_request_for_detection(2, [1, 0, 1])
        self.assertEqual(self.sim.processes[2]['request'], [1, 0, 1])
        self.assertEqual(self.sim.processes[2]['state'], 'Waiting')
        self.assertEqual((self.sim.available, [p['allocation'] for p in self.sim.processes]), before)
        self.sim.set_request_for_detection(2, [0, 0, 0])
        self.assertEqual(self.sim.processes[2]['state'], 'Ready')
        self.assertEqual(self.history.count('REQUEST'), 2)

    def test_detection_and_recovery_release_the_actual_victim_allocation(self):
        self.empty_scenario()
        self.sim.add_process('A', [2, 0, 0], [3, 0, 0], priority=1)
        self.sim.add_process('B', [1, 0, 0], [2, 0, 0], priority=5)
        self.sim.set_request_for_detection(0, [1, 0, 0])
        self.sim.set_request_for_detection(1, [1, 0, 0])
        result = self.sim.detection()
        self.assertTrue(result['deadlock'])
        self.assertEqual(result['blocked'], [0, 1])
        self.assertEqual(result['work_after'], [0, 10, 2])
        victim, after = self.sim.recover()
        self.assertEqual(victim['pid'], 0)
        self.assertEqual(victim['allocation'], [2, 0, 0])
        self.assertEqual(self.sim.processes[0]['state'], 'Terminated')
        self.assertEqual(self.sim.processes[0]['allocation'], [0, 0, 0])
        self.assertEqual(self.sim.available, [2, 10, 2])
        self.assertFalse(after['deadlock'])
        self.assertEqual(self.history.count('RECOVERY'), 1)
        self.assert_conserved()

    def test_recovery_on_clear_system_is_a_no_op(self):
        before = deepcopy((self.sim.processes, self.sim.available))
        victim, result = self.sim.recover()
        self.assertIsNone(victim)
        self.assertFalse(result['deadlock'])
        self.assertEqual((self.sim.processes, self.sim.available), before)
        self.assertEqual(self.history.count('RECOVERY'), 0)

    def test_victim_tie_break_uses_priority_then_pid(self):
        candidates = [
            {'pid': 0, 'allocation': [1, 1, 0], 'priority': 1},
            {'pid': 1, 'allocation': [1, 1, 0], 'priority': 4},
            {'pid': 2, 'allocation': [0, 2, 0], 'priority': 4},
        ]
        self.assertIs(choose_victim(candidates, [0, 1, 2]), candidates[2])
        self.assertIs(choose_victim(candidates, [0, 1]), candidates[1])
        self.assertIsNone(choose_victim(candidates, []))

    def test_release_helper_returns_resources_and_clears_request(self):
        process = {'allocation': [1, 2, 0], 'request': [0, 0, 1], 'state': 'Waiting'}
        self.assertEqual(release_process(process), [1, 2, 0])
        self.assertEqual(process, {'allocation': [0, 0, 0], 'request': [0, 0, 0], 'state': 'Terminated'})

    def test_challenge_resets_score_and_creates_four_valid_processes(self):
        self.sim.challenge_score = 30
        # A deterministic choice keeps this test repeatable without changing the RNG globally.
        with patch('core.simulator.random.randint', side_effect=lambda low, high: (low + high) // 2):
            self.sim.random_challenge()
        self.assertEqual(self.sim.challenge_score, 0)
        self.assertEqual([p['pid'] for p in self.sim.processes], [0, 1, 2, 3])
        self.assertEqual([p['name'] for p in self.sim.processes], ['Render', 'Backup', 'Indexer', 'Updater'])
        self.assertEqual(self.sim.next_pid, 4)
        for p in self.sim.processes:
            self.assertEqual(p['request'], [0, 0, 0])
            for j in range(3):
                self.assertLessEqual(p['allocation'][j], p['maximum'][j])
                self.assertLessEqual(p['maximum'][j], self.sim.total[j])
        self.assertEqual(self.history.count('CHALLENGE'), 1)
        self.assert_conserved()

    def test_history_survives_connection_reopen_and_retains_order(self):
        self.history.add('PROCESS', 'Created test process.')
        self.history.add('RECOVERY', 'Released test resources.')
        self.history.close()
        self.history = HistoryStore(self.path)
        self.assertEqual(self.history.count(), 3)
        self.assertEqual(self.history.count('RECOVERY'), 1)
        rows = self.history.recent(2)
        self.assertEqual([row[1] for row in rows], ['RECOVERY', 'PROCESS'])
        self.assertEqual(rows[0][2], 'Released test resources.')

    def test_read_only_analysis_does_not_mutate_the_scenario(self):
        before = deepcopy((self.sim.processes, self.sim.available))
        events_before = self.history.count()
        for _ in range(3):
            self.sim.safety()
            self.sim.detection()
        allocation, maximum, request, active = self.sim.matrices()
        allocation[0][0] = 999
        maximum[0][0] = 999
        request[0][0] = 999
        self.assertEqual((self.sim.processes, self.sim.available), before)
        self.assertEqual(self.history.count(), events_before)


if __name__ == '__main__':
    unittest.main()
