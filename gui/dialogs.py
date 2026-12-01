"""Dark informational dialogs with tkinter.messagebox's result API.

The adapter changes presentation only.  Existing callbacks still call
``messagebox.showinfo/showwarning/showerror`` and receive ``'ok'`` when the
single acknowledgement is dismissed.  No simulation state is accessed here.
"""

import tkinter as tk
from tkinter import font as tkfont, messagebox as native_messagebox, ttk

from .theme import BG, PANEL, PANEL_2, BORDER, TEXT, MUTED, RED, YELLOW, CYAN, FONT_UI
from .widgets import ActionButton, label


class _MessageboxAdapter:
    def showinfo(self, title=None, message=None, parent=None, **kwargs):
        return self._show('info', title, message, parent, **kwargs)

    def showwarning(self, title=None, message=None, parent=None, **kwargs):
        return self._show('warning', title, message, parent, **kwargs)

    def showerror(self, title=None, message=None, parent=None, **kwargs):
        return self._show('error', title, message, parent, **kwargs)

    def _show(self, severity, title, message, parent=None, **kwargs):
        owner = parent if parent is not None else tk._default_root
        if owner is None:
            # Keep the standard behaviour for standalone calls before an app
            # root exists; the application always supplies or owns a root.
            return getattr(native_messagebox, 'show' + severity)(
                title=title, message=message, **kwargs,
            )
        owner = owner.winfo_toplevel()
        accent, description = {
            'info': (CYAN, 'INFORMATION'),
            'warning': (YELLOW, 'ATTENTION'),
            'error': (RED, 'ACTION REQUIRED'),
        }[severity]
        prior_focus = owner.focus_get()
        prior_grab = owner.grab_current()
        prior_grab_status = prior_grab.grab_status() if prior_grab is not None else None
        dialog = tk.Toplevel(owner)
        dialog.withdraw()
        dialog.title('DeadlockX' if title is None else str(title))
        dialog.configure(bg=BG)
        dialog.transient(owner)
        dialog.resizable(False, False)
        surface = tk.Frame(dialog, bg=PANEL, bd=0, highlightthickness=1, highlightbackground=BORDER)
        surface.pack(fill='both', expand=True, padx=1, pady=1)
        tk.Frame(surface, bg=accent, height=3).pack(fill='x')
        label(surface, f'DEADLOCKX  /  {description}', tone=accent, size=8, mono=True).pack(
            anchor='w', padx=24, pady=(22, 12),
        )
        heading = tk.Frame(surface, bg=PANEL)
        heading.pack(fill='x', padx=24)
        marker = tk.Canvas(heading, width=26, height=30, bg=PANEL, bd=0, highlightthickness=0)
        marker.pack(side='left', anchor='n', padx=(0, 10), pady=1)
        if severity == 'info':
            marker.create_oval(2, 4, 22, 24, outline=accent, width=1.5)
            marker.create_oval(11, 9, 13, 11, fill=accent, outline='')
            marker.create_line(12, 14, 12, 20, fill=accent, width=2)
        elif severity == 'warning':
            marker.create_polygon(12, 3, 24, 25, 1, 25, outline=accent, fill=PANEL, width=1.5)
            marker.create_line(12, 10, 12, 17, fill=accent, width=2)
            marker.create_oval(11, 20, 13, 22, fill=accent, outline='')
        else:
            marker.create_oval(2, 4, 22, 24, outline=accent, width=1.5)
            marker.create_line(8, 10, 16, 18, fill=accent, width=2)
            marker.create_line(16, 10, 8, 18, fill=accent, width=2)
        heading_label = label(heading, 'DeadlockX' if title is None else str(title),
                              size=18, bold=True, wraplength=400)
        heading_label.pack(side='left', fill='x', expand=True)
        message_surface = tk.Frame(surface, bg=PANEL_2, bd=0,
                                   highlightthickness=1, highlightbackground=BORDER)
        message_surface.pack(fill='both', expand=True, padx=24, pady=(18, 0))
        message_surface.columnconfigure(0, weight=1)
        message_surface.rowconfigure(0, weight=1)
        content = '' if message is None else str(message)
        if kwargs.get('detail'):
            content += '\n\n' + str(kwargs['detail'])
        message_text = tk.Text(
            message_surface, bg=PANEL_2, fg=TEXT, font=(FONT_UI, 10),
            wrap='word', width=50, height=3, relief='flat', bd=0,
            highlightthickness=0, padx=15, pady=12, cursor='arrow',
            selectbackground=BORDER, selectforeground=TEXT,
            spacing1=2, spacing3=4, takefocus=True,
        )
        message_text.grid(row=0, column=0, sticky='nsew')
        scrollbar = ttk.Scrollbar(message_surface, orient='vertical', command=message_text.yview)
        scrollbar.grid(row=0, column=1, sticky='ns')
        message_text.configure(yscrollcommand=scrollbar.set)
        message_text.insert('1.0', content)
        message_text.configure(state='disabled')
        footer = tk.Frame(surface, bg=PANEL)
        footer.pack(fill='x', padx=24, pady=(20, 24))

        def dismiss(_event=None):
            if dialog.winfo_exists():
                if dialog.grab_current() == dialog:
                    dialog.grab_release()
                dialog.destroy()
            return 'break'

        button = ActionButton(footer, 'OK', dismiss, kind='primary', accent=accent, width=7)
        button.pack(side='right')
        dialog.bind('<Return>', dismiss)
        dialog.bind('<Escape>', dismiss)
        dialog.protocol('WM_DELETE_WINDOW', dismiss)
        screen_width, screen_height = owner.winfo_screenwidth(), owner.winfo_screenheight()
        width = min(520, max(screen_width - 48, 300))
        heading_label.configure(wraplength=max(width - 94, 180))
        dialog.update_idletasks()
        dialog.geometry(f'{width}x{dialog.winfo_reqheight()}')
        dialog.update_idletasks()
        count = message_text.count('1.0', 'end-1c', 'displaylines')
        lines = (count[0] if count else 0) + 1
        line_height = tkfont.Font(owner, font=message_text.cget('font')).metrics('linespace') + 6
        available_height = min(max(owner.winfo_height(), 420), screen_height - 60)
        max_lines = max(3, min(12, (available_height - 235) // max(line_height, 1)))
        message_text.configure(height=min(max(lines, 3), max_lines))
        if lines <= max_lines:
            scrollbar.grid_remove()
        dialog.update_idletasks()
        height = min(dialog.winfo_reqheight(), max(screen_height - 60, 220))
        x = max(0, min(owner.winfo_rootx() + (owner.winfo_width() - width) // 2, screen_width - width))
        y = max(0, min(owner.winfo_rooty() + (owner.winfo_height() - height) // 2, screen_height - height))
        dialog.geometry(f'{width}x{height}+{x}+{y}')
        try:
            dialog.deiconify()
            dialog.wait_visibility()
            dialog.grab_set()
            button.focus_set()
            owner.wait_window(dialog)
        finally:
            try:
                if dialog.winfo_exists():
                    dialog.grab_release()
                    dialog.destroy()
                if prior_grab is not None and prior_grab.winfo_exists():
                    if prior_grab_status == 'global':
                        prior_grab.grab_set_global()
                    else:
                        prior_grab.grab_set()
                if prior_focus is not None and prior_focus.winfo_exists():
                    prior_focus.focus_set()
                elif owner.winfo_exists():
                    owner.focus_set()
            except tk.TclError:
                # The owner can itself close while a modal is being dismissed.
                pass
        return 'ok'


messagebox = _MessageboxAdapter()
