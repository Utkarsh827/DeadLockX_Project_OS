"""Real modal interactions, isolated from the simulator and packaged database."""

import tkinter as tk
import unittest
from unittest.mock import patch

from gui.dialogs import messagebox
from gui.widgets import ask_text, configure_styles


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class DialogRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            root = tk.Tk()
            root.destroy()
        except tk.TclError as error:
            raise unittest.SkipTest(f'A desktop Tk display is required: {error}')

    def setUp(self):
        self.root = tk.Tk()
        self.root.geometry('900x650+0+0')
        configure_styles(self.root)
        self.errors = []
        self.root.report_callback_exception = lambda kind, value, tb: self.errors.append(value)
        self.root.update()
        self.timers = []

    def tearDown(self):
        for timer in self.timers:
            try:
                self.root.after_cancel(timer)
            except tk.TclError:
                pass
        self.root.destroy()
        self.assertEqual(self.errors, [], 'A modal callback raised an exception.')

    def schedule(self, action):
        def interact():
            dialogs = [w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel)]
            if not dialogs:
                self.errors.append(AssertionError('The expected modal did not open.'))
                return
            dialog = dialogs[-1]
            try:
                action(dialog)
            except Exception as error:
                self.errors.append(error)
                dialog.destroy()

        def timeout():
            dialogs = [w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel)]
            if dialogs:
                self.errors.append(AssertionError('The modal failed to close.'))
                for dialog in dialogs:
                    dialog.destroy()

        self.timers.append(self.root.after(80, interact))
        self.timers.append(self.root.after(2000, timeout))

    def click(self, dialog, text):
        button = next(w for w in descendants(dialog)
                      if isinstance(w, tk.Button) and w.cget('text') == text)
        button.invoke()

    def test_input_prompt_accepts_the_actual_edited_text(self):
        def enter(dialog):
            entry = next(w for w in descendants(dialog) if isinstance(w, tk.Entry))
            self.assertEqual(entry.get(), '0 0 0')
            entry.delete(0, 'end')
            entry.insert(0, '1 2 0')
            self.click(dialog, 'Continue')

        self.schedule(enter)
        result = ask_text(self.root, 'Resource request', 'Request CPU Memory Printer:', '0 0 0')
        self.assertEqual(result, '1 2 0')
        self.assertIsNone(self.root.grab_current())

    def test_input_prompt_cancel_returns_none(self):
        self.schedule(lambda dialog: self.click(dialog, 'Cancel'))
        self.assertIsNone(ask_text(self.root, 'Create process', 'Process name:', 'New Task'))
        self.assertIsNone(self.root.grab_current())

    def test_information_dialog_uses_default_root_and_returns_ok(self):
        self.schedule(lambda dialog: self.click(dialog, 'OK'))
        self.assertEqual(messagebox.showinfo('Safe state', 'Safe sequence: P0 → P1 → P2'), 'ok')
        self.assertIsNone(self.root.grab_current())

    def test_warning_dialog_returns_ok(self):
        self.schedule(lambda dialog: self.click(dialog, 'OK'))
        result = messagebox.showwarning('Recovery completed', 'Released resources: [2, 0, 0]', parent=self.root)
        self.assertEqual(result, 'ok')

    def test_error_dialog_returns_ok(self):
        self.schedule(lambda dialog: self.click(dialog, 'OK'))
        result = messagebox.showerror('Request failed', 'Request needs 3 non-negative values.', parent=self.root)
        self.assertEqual(result, 'ok')

    def test_long_result_is_complete_read_only_and_scrollable(self):
        content = '\n'.join(f'P{i}: allocation [1, 2, 0]; request [0, 1, 0].' for i in range(60))

        def inspect(dialog):
            text = next(w for w in descendants(dialog) if isinstance(w, tk.Text))
            self.assertEqual(text.cget('state'), 'disabled')
            self.assertEqual(text.get('1.0', 'end-1c'), content)
            self.assertLess(text.yview()[1], 1.0)
            text.yview_moveto(1.0)
            self.root.update_idletasks()
            self.assertEqual(text.yview()[1], 1.0)
            self.click(dialog, 'OK')

        self.schedule(inspect)
        self.assertEqual(messagebox.showinfo('Detailed result', content, parent=self.root), 'ok')

    def test_return_escape_and_window_close_all_acknowledge(self):
        for method in ('return', 'escape', 'close'):
            with self.subTest(method=method):
                def dismiss(dialog, how=method):
                    if how == 'close':
                        dialog.tk.call(dialog.protocol('WM_DELETE_WINDOW'))
                    else:
                        dialog.focus_force()
                        dialog.event_generate('<Return>' if how == 'return' else '<Escape>')
                self.schedule(dismiss)
                self.assertEqual(messagebox.showinfo('Result', 'Analysis complete.', parent=self.root), 'ok')

    def test_result_dialog_restores_existing_grab_and_focus(self):
        entry = tk.Entry(self.root)
        entry.pack()
        self.root.update()
        entry.focus_force()
        self.root.update()
        self.root.grab_set()
        self.schedule(lambda dialog: self.click(dialog, 'OK'))
        self.assertEqual(messagebox.showinfo('Result', 'Analysis complete.', parent=self.root), 'ok')
        self.root.update()
        self.assertIs(self.root.grab_current(), self.root)
        # The focus target survives even on a headless X server without a
        # window manager to reactivate the owner window.
        self.assertIs(self.root.focus_lastfor(), entry)
        self.root.grab_release()


class NativeFallbackTests(unittest.TestCase):
    def test_before_root_exists_adapter_uses_native_messagebox(self):
        with patch('gui.dialogs.tk._default_root', None), patch(
            'gui.dialogs.native_messagebox.showinfo', return_value='ok',
        ) as native:
            self.assertEqual(messagebox.showinfo('Standalone', 'A message.'), 'ok')
        native.assert_called_once_with(title='Standalone', message='A message.')


if __name__ == '__main__':
    unittest.main()
