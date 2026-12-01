"""Desktop integration checks for the premium presentation layer.

Run with ``python -m unittest discover -s tests -v`` on a desktop with Tk.
These tests skip cleanly when no graphical display is available. Each test uses
an independent temporary SQLite database, never the packaged database.
"""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from unittest.mock import patch

from core.simulator import Simulator
from database.history import HistoryStore
from gui.dashboard import DeadlockXApp


PAGES = ('Overview', 'Processes', 'Resources', 'Banker Lab', 'Live Graph',
         'Deadlock Lab', 'Recovery', 'Challenge', 'Analytics')


class DesktopRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            probe = tk.Tk()
            probe.withdraw()
            probe.destroy()
        except tk.TclError as error:
            raise unittest.SkipTest(f'A desktop Tk display is required: {error}')

    def setUp(self):
        self.directory = TemporaryDirectory()
        self.history = HistoryStore(Path(self.directory.name) / 'test.db')
        self.sim = Simulator(self.history)
        self.root = tk.Tk()
        self.callback_errors = []
        self.root.report_callback_exception = lambda kind, value, tb: self.callback_errors.append(value)
        self.patches = [patch(f'gui.dashboard.messagebox.{name}')
                        for name in ('showinfo', 'showwarning', 'showerror')]
        self.info, self.warning, self.error = [p.start() for p in self.patches]
        self.app = DeadlockXApp(self.root, self.sim, self.history)
        self.pump()

    def tearDown(self):
        try:
            self.root.destroy()
        finally:
            for p in reversed(self.patches):
                p.stop()
            self.history.close()
            self.directory.cleanup()
        self.assertEqual(self.callback_errors, [], 'A Tk callback raised an exception.')

    def pump(self):
        self.root.update_idletasks()
        self.root.update()

    def select_process(self, pid=0):
        self.app.show_page('Processes')
        self.pump()
        tree = self.app.process_tree
        item = next(item for item in tree.get_children()
                    if tree.item(item, 'values')[0] == f'P{pid}')
        tree.selection_set(item)
        tree.focus(item)
        tree.event_generate('<<TreeviewSelect>>')
        self.pump()
        return tree

    def test_all_nine_navigation_buttons_render_without_mutating_simulation(self):
        self.assertEqual(set(self.app.nav_buttons), set(PAGES))
        before = deepcopy((self.sim.processes, self.sim.available, self.sim.challenge_score))
        count = self.history.count()
        for page in PAGES:
            with self.subTest(page=page):
                self.app.nav_buttons[page].invoke()
                self.pump()
                self.assertEqual(self.app.selected_page, page)
                self.assertTrue(self.app.content.winfo_children())
        self.assertEqual((self.sim.processes, self.sim.available, self.sim.challenge_score), before)
        self.assertEqual(self.history.count(), count)

    def test_process_creation_callback_uses_real_simulator(self):
        with patch.object(self.app, 'dialog_entry', side_effect=['QA Task', '0 1 0', '1 2 1', '3']):
            self.app.add_process_dialog()
        self.pump()
        self.assertEqual(self.sim.processes[-1]['name'], 'QA Task')
        self.assertEqual(self.sim.processes[-1]['priority'], 3)
        self.assertEqual(self.sim.available, [1, 4, 1])
        self.assertEqual(self.history.count('PROCESS'), 1)
        self.error.assert_not_called()

    def test_selected_request_callback_grants_safe_resources(self):
        tree = self.select_process(0)
        with patch.object(self.app, 'dialog_entry', return_value='1 0 0'):
            self.app.request_dialog(tree)
        self.pump()
        self.assertEqual(self.sim.processes[0]['allocation'], [2, 2, 0])
        self.assertEqual(self.sim.processes[0]['state'], 'Running')
        self.assertEqual(self.sim.available, [0, 5, 1])
        self.assertEqual(self.history.count('GRANT'), 1)
        self.info.assert_called()
        self.error.assert_not_called()

    def test_cancelled_request_does_not_change_resources(self):
        tree = self.select_process(0)
        before = deepcopy((self.sim.processes, self.sim.available))
        count = self.history.count()
        with patch.object(self.app, 'dialog_entry', return_value=None):
            self.app.request_dialog(tree)
        self.assertEqual((self.sim.processes, self.sim.available), before)
        self.assertEqual(self.history.count(), count)

    def test_safety_feedback_uses_actual_pids_after_completion(self):
        self.sim.complete_process(0)
        before = deepcopy((self.sim.processes, self.sim.available))
        self.app.run_safety()
        self.pump()
        message = self.info.call_args.args[1]
        self.assertIn('P1', message)
        self.assertIn('P2', message)
        self.assertNotIn('P0', message)
        self.assertEqual((self.sim.processes, self.sim.available), before)

    def test_completion_callback_releases_selected_process_resources(self):
        tree = self.select_process(1)
        self.app.complete_selected(tree)
        self.pump()
        self.assertEqual(self.sim.processes[1]['state'], 'Completed')
        self.assertEqual(self.sim.available, [2, 6, 2])
        self.assertEqual(self.history.count('COMPLETE'), 1)
        self.error.assert_not_called()

    def test_detection_request_callback_preserves_the_request_workflow(self):
        tree = self.select_process(2)
        with patch.object(self.app, 'dialog_entry', return_value='0 1 0'):
            self.app.detection_request_dialog(tree)
        self.pump()
        self.assertEqual(self.sim.processes[2]['request'], [0, 1, 0])
        self.assertEqual(self.sim.processes[2]['state'], 'Waiting')
        self.assertEqual(self.sim.available, [1, 5, 1])
        self.assertEqual(self.history.count('REQUEST'), 1)
        self.error.assert_not_called()

    def test_recovery_callback_terminates_victim_and_displays_released_resources(self):
        self.sim.processes = []
        self.sim.available = self.sim.total[:]
        self.sim.next_pid = 0
        self.sim.add_process('A', [2, 0, 0], [3, 0, 0])
        self.sim.add_process('B', [1, 0, 0], [2, 0, 0])
        self.sim.set_request_for_detection(0, [1, 0, 0])
        self.sim.set_request_for_detection(1, [1, 0, 0])
        self.app.show_page('Recovery')
        self.app.run_recovery()
        self.pump()
        self.assertEqual(self.sim.processes[0]['state'], 'Terminated')
        self.assertEqual(self.sim.available, [2, 10, 2])
        self.assertFalse(self.sim.detection()['deadlock'])
        self.assertEqual(self.history.count('RECOVERY'), 1)
        self.assertIn('[2, 0, 0]', self.warning.call_args.args[1])

    def test_challenge_callbacks_keep_existing_scoring_and_reset_rules(self):
        self.app.challenge_check()
        self.assertEqual(self.sim.challenge_score, 10)
        self.app.challenge_check()
        self.assertEqual(self.sim.challenge_score, 20)
        self.assertEqual(self.history.count('SCORE'), 2)
        with patch('core.simulator.random.randint', side_effect=lambda low, high: (low + high) // 2):
            self.app.new_challenge()
        self.pump()
        self.assertEqual(self.sim.challenge_score, 0)
        self.assertEqual(len(self.sim.processes), 4)
        self.assertEqual(self.history.count('CHALLENGE'), 1)
        self.assertEqual(self.app.selected_page, 'Challenge')

    def test_graph_is_live_canvas_and_refresh_keeps_model_unchanged(self):
        self.app.show_page('Live Graph')
        self.pump()
        graph = self.app.graph_view
        self.assertIsInstance(graph.canvas, tk.Canvas)
        graph.refresh()
        self.pump()
        self.assertTrue(graph.canvas.find_all())
        self.sim.set_request_for_detection(0, [0, 1, 0])
        before = deepcopy((self.sim.processes, self.sim.available))
        graph.refresh()
        self.pump()
        self.assertEqual((self.sim.processes, self.sim.available), before)
        self.assertTrue(graph.canvas.find_all())

    def test_graph_node_selection_and_drag_are_real_and_presentation_only(self):
        self.app.show_page('Live Graph')
        self.pump()
        graph = self.app.graph_view
        graph.refresh()
        self.pump()
        before = deepcopy((self.sim.processes, self.sim.available))
        node = ('process', 0)
        original = graph._positions[node]
        x = round(original[0] - graph.canvas.canvasx(0))
        y = round(original[1] - graph.canvas.canvasy(0))
        graph.canvas.event_generate('<ButtonPress-1>', x=x, y=y)
        self.pump()
        self.assertEqual(graph.selected_node, node)
        self.assertIn('P0', graph.inspector_title.get())
        graph.canvas.event_generate('<B1-Motion>', x=x + 30, y=y + 20)
        graph.canvas.event_generate('<ButtonRelease-1>', x=x + 30, y=y + 20)
        self.pump()
        self.assertNotEqual(graph._positions[node], original)
        self.assertEqual((self.sim.processes, self.sim.available), before)
        graph.reset_layout()
        self.pump()
        self.assertEqual((self.sim.processes, self.sim.available), before)

    def test_minimum_desktop_size_keeps_all_navigation_accessible(self):
        self.root.geometry('1100x720')
        self.pump()
        for page in PAGES:
            self.app.nav_buttons[page].invoke()
            self.pump()
            self.assertEqual(self.app.selected_page, page)
            button = self.app.nav_buttons[page]
            self.assertGreater(button.winfo_width(), 0)
            self.assertGreater(button.winfo_height(), 0)
            self.assertLessEqual(button.winfo_rooty() + button.winfo_height(),
                                 self.root.winfo_rooty() + self.root.winfo_height())


class EntryPointRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        DesktopRegressionTests.setUpClass()

    def test_main_entry_point_launches_event_loop_and_closes_cleanly(self):
        import main as entrypoint
        native_tk = tk.Tk
        errors = []

        def temporary_root():
            root = native_tk()
            root.report_callback_exception = lambda kind, value, tb: errors.append(value)
            # Exercise the real close handler registered by main.main().
            root.after(250, lambda: root.tk.call(root.protocol('WM_DELETE_WINDOW')))
            return root

        with TemporaryDirectory() as directory:
            path = Path(directory) / 'launch.db'
            with patch.object(entrypoint, 'DB_PATH', path), patch.object(entrypoint.tk, 'Tk', temporary_root):
                entrypoint.main()
            self.assertTrue(path.exists())
            history = HistoryStore(path)
            try:
                self.assertEqual(history.count('SYSTEM'), 1)
            finally:
                history.close()
        self.assertEqual(errors, [])


if __name__ == '__main__':
    unittest.main()
