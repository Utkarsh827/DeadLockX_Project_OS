"""DeadlockX desktop presentation.

The command centre reads the original Simulator and HistoryStore contracts.
All mutations stay in the original action handlers and backend modules.
"""

import tkinter as tk
from tkinter import ttk

from .theme import *
from .widgets import (
    configure_styles, label, Panel, ActionButton, StatusChip, MetricStrip,
    ResourceMeter, DataTable, VectorDisplay, EmptyState, ask_text,
)
from .graph import ResourceGraph
from .lab_pages import AnalysisPages
from .dialogs import messagebox


PAGES = (
    ("Overview", "Resource orchestration at a glance.", "01", "Monitor"),
    ("Processes", "Manage process lifecycles and resource requests.", "02", "Monitor"),
    ("Resources", "Inspect capacity, allocation and available instances.", "03", "Monitor"),
    ("Banker Lab", "Explore maximum claims and verify a safe completion order.", "04", "Simulate"),
    ("Live Graph", "Trace the live relationships between processes and resources.", "05", "Simulate"),
    ("Deadlock Lab", "Analyze outstanding requests and identify blocked processes.", "06", "Simulate"),
    ("Recovery", "Resolve blocked sets and track released resources.", "07", "Operate"),
    ("Challenge", "Practice allocation decisions in a generated scenario.", "08", "Operate"),
    ("Analytics", "Read session metrics and the persistent event history.", "09", "Operate"),
)


class DeadlockXApp(AnalysisPages):
    def __init__(self, root, simulator, history):
        self.root = root
        self.sim = simulator
        self.history = history
        self.root.title("DEADLOCKX — Neural Command Center")
        width = min(1440, max(1040, self.root.winfo_screenwidth() - 64))
        height = min(880, max(680, self.root.winfo_screenheight() - 90))
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(1040, 680)
        self.root.configure(bg=BG)
        self.selected_page = "Overview"
        self._selected_process_pid = None
        self._nav_rows = {}
        self.configure_style()
        self.build_shell()
        self.show_page("Overview")

    def configure_style(self):
        self.style = configure_styles(self.root)

    def _brand(self, parent):
        brand = tk.Frame(parent, bg=PANEL)
        brand.pack(fill="x", padx=20, pady=(22, 20))
        mark = tk.Canvas(brand, width=34, height=36, bg=PANEL, bd=0, highlightthickness=0)
        mark.pack(side="left", padx=(0, 9))
        mark.create_polygon(3, 4, 11, 4, 31, 30, 23, 30, fill=TEXT, outline="")
        mark.create_polygon(23, 4, 31, 4, 11, 30, 3, 30, fill=CYAN, outline="")
        mark.create_rectangle(27, 0, 33, 6, fill=RED, outline="")
        lockup = tk.Frame(brand, bg=PANEL)
        lockup.pack(side="left", fill="x", expand=True)
        label(lockup, "DEADLOCKX", size=14, bold=True).pack(anchor="w")
        label(lockup, "NEURAL COMMAND CENTER", size=6, mono=True, tone=MUTED).pack(anchor="w", pady=(3, 0))
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", padx=20, pady=(0, 13))

    def _draw_nav_icon(self, canvas, name, color):
        canvas.delete("all")
        common = dict(fill=color, width=1.5)
        if name == "Overview":
            for x, y in ((3, 3), (13, 3), (3, 13), (13, 13)):
                canvas.create_rectangle(x, y, x + 6, y + 6, outline=color, width=1.3)
        elif name == "Processes":
            for y in (5, 11, 17):
                canvas.create_oval(2, y - 1, 4, y + 1, fill=color, outline="")
                canvas.create_line(8, y, 20, y, **common)
        elif name == "Resources":
            canvas.create_rectangle(5, 5, 17, 17, outline=color, width=1.5)
            canvas.create_rectangle(9, 9, 13, 13, outline=color, width=1)
            for x in (8, 14):
                canvas.create_line(x, 1, x, 4, **common)
                canvas.create_line(x, 18, x, 21, **common)
                canvas.create_line(1, x, 4, x, **common)
                canvas.create_line(18, x, 21, x, **common)
        elif name == "Banker Lab":
            canvas.create_line(5, 2, 2, 2, 2, 20, 5, 20, **common)
            canvas.create_line(17, 2, 20, 2, 20, 20, 17, 20, **common)
            for x in (8, 14):
                for y in (6, 11, 16):
                    canvas.create_rectangle(x - 1, y - 1, x + 1, y + 1, fill=color, outline="")
        elif name == "Live Graph":
            canvas.create_line(5, 5, 17, 6, 11, 17, 5, 5, **common)
            for x, y in ((5, 5), (17, 6), (11, 17)):
                canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=canvas.cget("bg"), outline=color, width=1.5)
        elif name == "Deadlock Lab":
            canvas.create_polygon(11, 2, 21, 20, 1, 20, fill="", outline=color, width=1.5)
            canvas.create_line(11, 8, 11, 13, **common)
            canvas.create_oval(10, 16, 12, 18, fill=color, outline="")
        elif name == "Recovery":
            canvas.create_arc(3, 3, 19, 19, start=35, extent=290, outline=color, style="arc", width=1.5)
            canvas.create_line(18, 2, 19, 8, 13, 7, **common)
            canvas.create_line(8, 11, 11, 14, 16, 8, **common)
        elif name == "Challenge":
            canvas.create_polygon(12, 1, 4, 13, 10, 13, 8, 22, 19, 9, 12, 9, fill="", outline=color, width=1.5)
        else:
            for x, y in ((3, 13), (10, 7), (17, 3)):
                canvas.create_rectangle(x, y, x + 3, 20, outline=color, width=1.3)

    def build_shell(self):
        self.sidebar = tk.Frame(self.root, bg=PANEL, width=224, bd=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Frame(self.root, bg=BORDER, width=1).pack(side="left", fill="y")
        self._brand(self.sidebar)
        self.nav_buttons = {}
        previous_group = None
        for name, subtitle, index, group in PAGES:
            if group != previous_group:
                label(self.sidebar, group.upper(), tone=MUTED, size=7, bold=True).pack(
                    anchor="w", padx=22, pady=(9 if previous_group else 0, 6))
                previous_group = group
            row = tk.Frame(self.sidebar, bg=PANEL, height=39, cursor="hand2")
            row.pack(fill="x", padx=11, pady=1)
            row.pack_propagate(False)
            rail = tk.Frame(row, width=3, bg=PANEL)
            rail.pack(side="left", fill="y", pady=7)
            icon = tk.Canvas(row, width=22, height=24, bg=PANEL, highlightthickness=0, cursor="hand2")
            icon.pack(side="left", padx=(11, 8))
            self._draw_nav_icon(icon, name, MUTED)
            number = label(row, index, tone=MUTED, size=8, mono=True, cursor="hand2")
            number.pack(side="right", padx=(4, 11))
            button = tk.Button(row, text=name, command=lambda n=name: self.show_page(n),
                               bg=PANEL, fg=MUTED, activebackground=PANEL_2, activeforeground=TEXT,
                               relief="flat", bd=0, highlightthickness=1,
                               highlightbackground=PANEL, highlightcolor=CYAN, anchor="w",
                               font=(FONT_UI, 10), padx=0, pady=8, cursor="hand2", takefocus=True)
            button.pack(side="left", fill="both", expand=True)
            for widget in (row, icon, number, rail):
                widget.bind("<Button-1>", lambda e, n=name: self.show_page(n), add="+")
            for widget in (row, icon, number, rail, button):
                widget.bind("<Enter>", lambda e, n=name: self._nav_hover(n, True), add="+")
                widget.bind("<Leave>", lambda e, n=name: self._nav_hover(n, False), add="+")
            button.bind("<Return>", lambda e, n=name: self.show_page(n), add="+")
            self.nav_buttons[name] = button
            self._nav_rows[name] = (row, rail, icon, number)

        engine = tk.Frame(self.sidebar, bg=PANEL)
        engine.pack(side="bottom", fill="x", padx=20, pady=(15, 17))
        tk.Frame(engine, bg=BORDER, height=1).pack(fill="x", pady=(0, 12))
        label(engine, "SIMULATION ENGINE", size=7, bold=True, tone=MUTED).pack(anchor="w")
        line = tk.Frame(engine, bg=PANEL)
        line.pack(fill="x", pady=(7, 4))
        led = tk.Canvas(line, width=10, height=12, bg=PANEL, highlightthickness=0)
        led.pack(side="left", padx=(0, 6))
        led.create_oval(2, 3, 8, 9, fill=GREEN, outline="")
        label(line, "Online", size=10, tone=GREEN, bold=True).pack(side="left")
        label(line, "LOCAL", size=7, mono=True, tone=MUTED).pack(side="right")
        self.sidebar_status = label(engine, "", size=8, tone=MUTED, mono=True)
        self.sidebar_status.pack(anchor="w")

        self.main = tk.Frame(self.root, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)
        self.header = tk.Frame(self.main, bg=BG)
        self.header.pack(fill="x", padx=26, pady=(21, 17))
        head_row = tk.Frame(self.header, bg=BG)
        head_row.pack(fill="x")
        self.breadcrumb = label(head_row, "", tone=MUTED, size=8, mono=True)
        self.breadcrumb.pack(side="left")
        self.header_status = StatusChip(head_row, "SYSTEM ONLINE", accent=GREEN, bg=BG)
        self.header_status.pack(side="right")
        self.page_title = label(self.header, "", size=26, bold=True)
        self.page_title.pack(anchor="w", pady=(5, 3))
        self.page_subtitle = label(self.header, "", tone=MUTED, size=10, wraplength=900)
        self.page_subtitle.pack(fill="x")
        self.fit_label(self.page_subtitle)

        footer = tk.Frame(self.main, bg=BG)
        footer.pack(side="bottom", fill="x", padx=26, pady=(8, 12))
        tk.Frame(footer, bg=BORDER, height=1).pack(fill="x", pady=(0, 8))
        self.footer_left = label(footer, "CPU  /  MEMORY  /  PRINTER", size=7, mono=True, tone=MUTED)
        self.footer_left.pack(side="left")
        self.footer_right = label(footer, "", size=7, mono=True, tone=MUTED)
        self.footer_right.pack(side="right")

        workspace = tk.Frame(self.main, bg=BG)
        workspace.pack(fill="both", expand=True, padx=(26, 14))
        self.content_canvas = tk.Canvas(workspace, bg=BG, bd=0, highlightthickness=0,
                                        yscrollincrement=24)
        self.content_scrollbar = ttk.Scrollbar(workspace, orient="vertical", command=self.content_canvas.yview)
        self.content_scrollbar.pack(side="right", fill="y", padx=(6, 0))
        self.content_canvas.pack(side="left", fill="both", expand=True)
        self.content_canvas.configure(yscrollcommand=self.content_scrollbar.set)
        self.content = tk.Frame(self.content_canvas, bg=BG)
        self._content_window = self.content_canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.content.bind("<Configure>", self._content_resize, add="+")
        self.content_canvas.bind("<Configure>", self._viewport_resize, add="+")
        self.root.bind("<MouseWheel>", self._wheel, add="+")
        self.root.bind("<Button-4>", self._wheel, add="+")
        self.root.bind("<Button-5>", self._wheel, add="+")

    def _nav_hover(self, name, hover):
        if name == self.selected_page:
            return
        row, rail, icon, number = self._nav_rows[name]
        bg = PANEL_2 if hover else PANEL
        fg = TEXT if hover else MUTED
        row.configure(bg=bg)
        rail.configure(bg=bg)
        icon.configure(bg=bg)
        number.configure(bg=bg, fg=fg)
        self.nav_buttons[name].configure(bg=bg, fg=fg, highlightbackground=bg)
        self._draw_nav_icon(icon, name, fg)

    def _content_resize(self, _event=None):
        self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))

    def _viewport_resize(self, event):
        self.content_canvas.itemconfigure(self._content_window, width=event.width)

    def _wheel(self, event):
        # Scroll tables and the graph locally; the surrounding page remains independent.
        if event.widget.winfo_class() in ("Treeview", "Text", "Listbox", "Entry", "TEntry"):
            return
        ancestor = event.widget
        while ancestor is not None:
            if isinstance(ancestor, ResourceGraph):
                return
            ancestor = getattr(ancestor, "master", None)
        if self.content.winfo_height() <= self.content_canvas.winfo_height():
            return
        if getattr(event, "num", None) == 4:
            steps = -2
        elif getattr(event, "num", None) == 5:
            steps = 2
        else:
            delta = getattr(event, "delta", 0)
            steps = -int(delta / 120) if abs(delta) >= 120 else (-1 if delta > 0 else 1)
        self.content_canvas.yview_scroll(steps, "units")

    def clear_content(self):
        for child in self.content.winfo_children():
            child.destroy()
        self.content_canvas.yview_moveto(0)

    def show_page(self, name):
        self.selected_page = name
        metadata = next(page for page in PAGES if page[0] == name)
        self.breadcrumb.configure(text=f"WORKSPACE  /  {metadata[3].upper()}  /  {metadata[2]}")
        self.page_title.configure(text=name)
        self.page_subtitle.configure(text=metadata[1])
        for nav, button in self.nav_buttons.items():
            active = nav == name
            row, rail, icon, number = self._nav_rows[nav]
            bg = PANEL_2 if active else PANEL
            fg = TEXT if active else MUTED
            row.configure(bg=bg)
            rail.configure(bg=CYAN if active else bg)
            icon.configure(bg=bg)
            number.configure(bg=bg, fg=CYAN if active else MUTED)
            button.configure(bg=bg, fg=fg, highlightbackground=bg,
                             font=(FONT_UI, 10, "bold" if active else "normal"))
            self._draw_nav_icon(icon, nav, CYAN if active else MUTED)
        self.clear_content()
        method = {
            "Overview": self.page_overview, "Processes": self.page_processes,
            "Resources": self.page_resources, "Banker Lab": self.page_banker,
            "Live Graph": self.page_graph, "Deadlock Lab": self.page_deadlock,
            "Recovery": self.page_recovery, "Challenge": self.page_challenge,
            "Analytics": self.page_analytics,
        }[name]
        method()
        active_count = len(self.active_processes())
        self.sidebar_status.configure(text=f"{active_count:02d} active  /  {len(self.sim.total):02d} classes")
        self.footer_right.configure(text=f"SQLITE CONNECTED  /  {self.history.count():04d} EVENTS")
        self.content.update_idletasks()
        self._content_resize()
        self.content_canvas.yview_moveto(0)

    @staticmethod
    def fit_label(widget):
        widget.bind("<Configure>", lambda e: widget.configure(wraplength=max(80, e.width)), add="+")
        return widget

    def note(self, parent, text, accent=MUTED):
        frame = tk.Frame(parent, bg=parent.cget("bg"))
        frame.pack(fill="x", padx=16 if parent.cget("bg") == PANEL else 0, pady=(12, 14))
        tk.Frame(frame, width=2, bg=BORDER if accent == MUTED else accent).pack(side="left", fill="y", padx=(0, 11))
        item = label(frame, text, tone=accent, size=9, wraplength=780)
        item.pack(side="left", fill="x", expand=True)
        self.fit_label(item)
        return frame

    def actions(self, parent, items):
        """Responsive action row; every button retains its original callback."""
        frame = tk.Frame(parent, bg=parent.cget("bg"))
        frame.pack(fill="x", padx=16 if parent.cget("bg") == PANEL else 0, pady=(12, 14))
        buttons = []
        for text, command, kind, accent in items:
            button = ActionButton(frame, text, command, kind=kind, accent=accent)
            buttons.append(button)
        state = {"layout": None}

        def reflow(event=None):
            width = max(event.width if event else frame.winfo_width(), 1)
            positions, x, row, column = [], 0, 0, 0
            for button in buttons:
                needed = button.winfo_reqwidth() + 9
                if x and x + needed > width:
                    row, column, x = row + 1, 0, 0
                positions.append((row, column))
                x += needed
                column += 1
            layout = tuple(positions)
            if layout == state["layout"]:
                return
            state["layout"] = layout
            for button, (r, c) in zip(buttons, positions):
                button.grid(row=r, column=c, sticky="w", padx=(0, 9), pady=3)
        frame.bind("<Configure>", reflow, add="+")
        for i, button in enumerate(buttons):
            button.grid(row=0, column=i, sticky="w", padx=(0, 9), pady=3)
        frame.buttons = buttons
        return frame

    def sequence(self, parent, pids, accent=GREEN, empty="No process completions"):
        frame = tk.Frame(parent, bg=parent.cget("bg"))
        frame.pack(fill="x", padx=18, pady=(8, 14))
        if not pids:
            item = label(frame, empty, tone=MUTED, size=10)
            item.pack(fill="x")
            self.fit_label(item)
            return frame
        text = "  →  ".join(str(pid) if str(pid).startswith("P") else f"P{pid}" for pid in pids)
        item = label(frame, text, tone=accent, mono=True, size=13, bold=True, wraplength=800,
                     bg=PANEL_2, padx=13, pady=12)
        item.pack(fill="x")
        self.fit_label(item)
        return frame

    def action_button(self, parent, text, command, color=RED):
        """Keep the original button helper contract for existing integrations."""
        kind = "primary" if color == GREEN else "danger" if color == RED else "secondary"
        button = ActionButton(parent, text, command, kind=kind, accent=color)
        button.pack(side="left", padx=(0, 9), pady=4)
        return button

    def card(self, parent, title, value, accent=GREEN, subtitle=""):
        return MetricStrip(parent, [dict(label=title, value=value, accent=accent, detail=subtitle)])

    def section(self, parent, title):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        label(frame, title, size=10, bold=True).pack(anchor="w", padx=16, pady=14)
        return frame

    def table(self, parent, columns, rows, height=8):
        # Original helper remains available; new page layouts use DataTable for scrolling.
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=height)
        for column in columns:
            tree.heading(column, text=column.upper())
            tree.column(column, width=120, minwidth=65, anchor="center")
        for row in rows:
            tree.insert("", "end", values=row)
        return tree

    def dialog_entry(self, title, prompt, initial=""):
        return ask_text(self.root, title, prompt, initial)

    def page_overview(self):
        active = self.active_processes()
        safe = self.sim.safety()["safe"]
        detection = self.sim.detection()
        MetricStrip(self.content, [
            dict(label="Active processes", value=f"{len(active):02d}", accent=CYAN, detail="Live process count"),
            dict(label="Resource types", value=f"{len(self.sim.total):02d}", accent=TEXT, detail="Managed resource classes"),
            dict(label="Banker status", value="SAFE" if safe else "UNSAFE", accent=GREEN if safe else RED, detail="Maximum-claim analysis"),
            dict(label="Deadlock status", value="FOUND" if detection["deadlock"] else "CLEAR", accent=RED if detection["deadlock"] else GREEN, detail="Current-request analysis"),
        ]).pack(fill="x", pady=(0, 17))

        instruments = tk.Frame(self.content, bg=BG)
        instruments.pack(fill="x")
        instruments.columnconfigure(0, weight=7, minsize=430, uniform="overview")
        instruments.columnconfigure(1, weight=3, minsize=228, uniform="overview")
        snapshot = Panel(instruments, "Process snapshot", subtitle="All registered processes and their current state.", badge=f"{len(self.sim.processes):02d} RECORDS")
        snapshot.grid(row=0, column=0, sticky="nsew", padx=(0, 15))
        overview_table = DataTable(snapshot.body,
                                  ("PID", "Name", "State", "Allocation", "Maximum", "Request", "Priority"),
                                  self.process_rows(), height=7,
                                  widths={"Name": 130, "Allocation": 108, "Maximum": 108, "Request": 108})
        overview_table.pack(fill="both", expand=True, padx=12, pady=12)
        self.overview_tree = overview_table.tree
        available = Panel(instruments, "Resource availability", badge="LIVE", accent=GREEN)
        available.grid(row=0, column=1, sticky="nsew")
        for index, name in enumerate(self.sim.resource_names):
            ResourceMeter(available.body, name, self.sim.total[index] - self.sim.available[index],
                          self.sim.total[index], accent=(CYAN, GREEN, YELLOW)[index % 3], compact=True).pack(
                              fill="x", padx=17, pady=(17 if index == 0 else 11, 9))
        self.note(available.body, "Free instances return to the pool when a process completes or recovery releases them.")

        operations = Panel(self.content, "Quick operations", subtitle="Control the simulation from one place.", accent=RED)
        operations.pack(fill="x", pady=(17, 0))
        self.actions(operations.body, [
            ("＋ New Process", self.add_process_dialog, "primary", CYAN),
            ("Run Safety Check", self.run_safety, "secondary", GREEN),
            ("Open Deadlock Lab", lambda: self.show_page("Deadlock Lab"), "secondary", RED),
        ])
        self.note(self.content, "Safety uses each process’s declared maximum claim. Deadlock detection uses its current outstanding request.")

    def page_processes(self):
        heading = tk.Frame(self.content, bg=BG)
        heading.pack(fill="x", pady=(0, 14))
        title = tk.Frame(heading, bg=BG)
        title.pack(side="left")
        label(title, "PROCESS REGISTRY", size=8, tone=MUTED, bold=True).pack(anchor="w")
        label(title, f"{len(self.sim.processes):02d} processes  /  {len(self.active_processes()):02d} active", size=12, mono=True).pack(anchor="w", pady=(5, 0))
        ActionButton(heading, "＋ Create Process", self.add_process_dialog, kind="primary", accent=CYAN).pack(side="right")
        panel = Panel(self.content, "Process control center", subtitle="Select a row to inspect allocation, maximum claim and outstanding requests.", badge="CPU / MEM / PRINT")
        panel.pack(fill="x")
        table = DataTable(panel.body,
                          ("PID", "Name", "State", "Allocation", "Maximum", "Request", "Priority"),
                          self.process_rows(), height=7)
        table.pack(fill="both", expand=True, padx=13, pady=13)
        self.process_tree = tree = table.tree

        inspector = tk.Frame(panel.body, bg=PANEL_2)
        inspector.pack(fill="x", padx=13, pady=(0, 13))
        self.process_selection_label = label(inspector, "NO PROCESS SELECTED", size=9, bold=True, tone=CYAN)
        self.process_selection_label.pack(fill="x", padx=13, pady=(12, 5))
        self.fit_label(self.process_selection_label)
        self.process_selection_detail = label(inspector, "Select a process in the registry to enable a focused inspection.", tone=MUTED, size=9)
        self.process_selection_detail.pack(fill="x", padx=13, pady=(0, 12))
        self.fit_label(self.process_selection_detail)

        def selection_changed(_event=None):
            selected = tree.selection()
            if not selected:
                return
            pid = int(tree.item(selected[0], "values")[0][1:])
            self._selected_process_pid = pid
            process = next(p for p in self.sim.processes if p["pid"] == pid)
            state = process["state"]
            tone = {"Waiting": YELLOW, "Running": GREEN, "Terminated": RED, "Completed": MUTED}.get(state, CYAN)
            self.process_selection_label.configure(text=f"P{pid}  /  {process['name']}", fg=tone)
            self.process_selection_detail.configure(
                text=f"{state}   ·   Priority {process['priority']}   ·   Allocation {process['allocation']}   ·   Maximum {process['maximum']}   ·   Request {process['request']}")
        tree.bind("<<TreeviewSelect>>", selection_changed, add="+")
        for item in tree.get_children():
            if tree.item(item, "values")[0] == f"P{self._selected_process_pid}":
                tree.selection_set(item)
                tree.focus(item)
                tree.see(item)
                selection_changed()
                break

        self.actions(self.content, [
            ("Request Resources", lambda: self.request_dialog(tree), "primary", CYAN),
            ("Complete Selected", lambda: self.complete_selected(tree), "secondary", GREEN),
            ("Set Detection Request", lambda: self.detection_request_dialog(tree), "secondary", YELLOW),
        ])
        self.note(self.content, "Resource vectors always follow CPU / Memory / Printer. Requests are checked by the original Banker’s Algorithm before resources are granted.")

    def _resource_dial(self, parent, index, accent):
        canvas = tk.Canvas(parent, width=220, height=145, bg=PANEL, highlightthickness=0, bd=0)
        canvas.pack(fill="x", padx=16, pady=(12, 2))
        total = self.sim.total[index]
        used = total - self.sim.available[index]
        percent = used / total * 100 if total else 0

        def draw(_event=None):
            canvas.delete("all")
            width = max(canvas.winfo_width(), 180)
            cx, cy, radius = width / 2, 76, 58
            box = (cx - radius, cy - radius, cx + radius, cy + radius)
            canvas.create_arc(*box, start=215, extent=-250, style="arc", outline=BORDER, width=8)
            if percent:
                canvas.create_arc(*box, start=215, extent=-250 * min(percent, 100) / 100,
                                  style="arc", outline=accent, width=8)
            canvas.create_text(cx, cy - 3, text=f"{percent:.0f}%", fill=TEXT, font=(FONT_MONO, 28, "bold"))
            canvas.create_text(cx, cy + 25, text="ALLOCATED", fill=MUTED, font=(FONT_UI, 7, "bold"))
            canvas.create_text(cx - 67, cy + 56, text="0", fill=MUTED, font=(FONT_MONO, 7))
            canvas.create_text(cx + 64, cy + 56, text="100", fill=MUTED, font=(FONT_MONO, 7))
        canvas.bind("<Configure>", draw, add="+")
        return canvas

    def page_resources(self):
        pool = tk.Frame(self.content, bg=BG)
        pool.pack(fill="x", pady=(0, 17))
        kinds = ("CPU tokens", "Memory units", "Printer devices")
        for index, name in enumerate(self.sim.resource_names):
            accent = (CYAN, GREEN, YELLOW)[index % 3]
            pool.columnconfigure(index, weight=1, uniform="resource")
            panel = Panel(pool, name, subtitle=kinds[index] if index < len(kinds) else "Resource instances", badge=f"R{index}", accent=accent)
            panel.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 14, 0))
            self._resource_dial(panel.body, index, accent)
            count = tk.Frame(panel.body, bg=PANEL)
            count.pack(fill="x", padx=18, pady=(4, 15))
            label(count, "AVAILABLE", size=8, bold=True, tone=MUTED).pack(side="left")
            label(count, f"{self.sim.available[index]} / {self.sim.total[index]}", tone=accent, mono=True, size=18, bold=True).pack(side="right")
            ResourceMeter(panel.body, "Capacity", self.sim.total[index] - self.sim.available[index],
                          self.sim.total[index], accent=accent, compact=True).pack(fill="x", padx=18, pady=(0, 18))
        allocation = Panel(self.content, "Allocation ledger", subtitle="Current holdings by active process. Totals stay fixed throughout the session.", badge="LIVE VALUES")
        allocation.pack(fill="x")
        rows = [(f"P{p['pid']}", p["name"], *p["allocation"], sum(p["allocation"])) for p in self.active_processes()]
        DataTable(allocation.body, ("PID", "Process", *self.sim.resource_names, "Total"), rows,
                  height=min(max(len(rows), 3), 6), widths={"Process": 200}).pack(fill="x", padx=13, pady=13)
        self.note(self.content, "RESOURCE MODEL  /  CPU tokens, Memory units and Printer devices represent interchangeable instances within each class. Completing a process or terminating a recovery victim releases its allocation. The live graph shows resource classes; its edge labels show instance counts.")

    def page_graph(self):
        panel = Panel(self.content, "Live resource allocation graph", subtitle="Select a node to inspect its connections. Drag nodes to arrange the current view.", badge="INTERACTIVE", accent=CYAN)
        panel.pack(fill="both", expand=True)
        self.graph_view = ResourceGraph(panel.body, self.sim)
        self.graph_view.pack(fill="both", expand=True, padx=12, pady=12)

    def run_safety(self):
        result = self.sim.safety()
        if result["safe"]:
            active = self.active_processes()
            sequence = " → ".join(f"P{active[i]['pid']}" for i in result["sequence"])
            messagebox.showinfo("Safe state", "Safe sequence: " + sequence, parent=self.root)
        else:
            messagebox.showwarning("Unsafe state", "No complete safe sequence exists.", parent=self.root)
        self.show_page("Overview")


    def active_processes(self):
        return [p for p in self.sim.processes if p["state"] not in ("Terminated", "Completed")]

    def process_rows(self):
        return [
            (f"P{p['pid']}", p["name"], p["state"], str(p["allocation"]),
             str(p["maximum"]), str(p["request"]), p["priority"])
            for p in self.sim.processes
        ]

    def parse_values(self, value, label):
        try:
            parts = [int(x.strip()) for x in value.replace(",", " ").split()]
        except Exception:
            raise ValueError(f"{label} must be space-separated whole numbers.")
        if len(parts) != len(self.sim.total) or any(x < 0 for x in parts):
            raise ValueError(f"{label} needs {len(self.sim.total)} non-negative values.")
        return parts

    def add_process_dialog(self):
        name = self.dialog_entry("Create process", "Process name:", "New Task")
        if not name:
            return
        allocation = self.dialog_entry("Create process", "Initial allocation (CPU Memory Printer):", "0 0 0")
        maximum = self.dialog_entry("Create process", "Maximum claim (CPU Memory Printer):", "1 2 1")
        priority = self.dialog_entry("Create process", "Priority (1-5):", "2")
        if allocation is None or maximum is None or priority is None:
            return
        try:
            self.sim.add_process(name, self.parse_values(allocation, "Allocation"),
                                 self.parse_values(maximum, "Maximum"), priority=int(priority))
            self.show_page(self.selected_page)
        except Exception as error:
            messagebox.showerror("Cannot create process", str(error))

    def selected_pid(self, tree):
        selection = tree.selection()
        if not selection:
            messagebox.showinfo("Select process", "Select a process row first.")
            return None
        return int(tree.item(selection[0], "values")[0][1:])

    def request_dialog(self, tree):
        pid = self.selected_pid(tree)
        if pid is None:
            return
        value = self.dialog_entry("Resource request", "Request CPU Memory Printer:", "1 0 0")
        if value is None:
            return
        try:
            result = self.sim.request_resources(pid, self.parse_values(value, "Request"))
            messagebox.showinfo("Banker's decision", result["reason"])
            self.show_page("Processes")
        except Exception as error:
            messagebox.showerror("Request failed", str(error))

    def detection_request_dialog(self, tree):
        pid = self.selected_pid(tree)
        if pid is None:
            return
        value = self.dialog_entry("Outstanding request", "Set current request CPU Memory Printer:", "0 1 0")
        if value is None:
            return
        try:
            self.sim.set_request_for_detection(pid, self.parse_values(value, "Request"))
            self.show_page("Processes")
        except Exception as error:
            messagebox.showerror("Invalid request", str(error))

    def complete_selected(self, tree):
        pid = self.selected_pid(tree)
        if pid is None:
            return
        try:
            self.sim.complete_process(pid)
            self.show_page("Processes")
        except Exception as error:
            messagebox.showerror("Cannot complete", str(error))

    def run_recovery(self):
        victim, result = self.sim.recover()
        if victim:
            messagebox.showwarning("Recovery completed",
                                   f"Victim selected: P{victim['pid']} ({victim['name']})\n"
                                   f"Released resources: {victim['allocation']}\n\n"
                                   "The victim process was terminated to break the blocked set.")
        else:
            messagebox.showinfo("No recovery needed", "No deadlock was detected.")
        self.show_page("Recovery")

    def new_challenge(self):
        self.sim.random_challenge()
        self.show_page("Challenge")
        messagebox.showinfo("Challenge generated", "A fresh four-process resource scenario is ready.")

    def challenge_check(self):
        result = self.sim.safety()
        if result["safe"]:
            self.sim.challenge_score += 10
            self.history.add("SCORE", "Challenge completed: safe state identified (+10).")
            messagebox.showinfo("Correct analysis", "The system is SAFE. +10 points!")
        else:
            messagebox.showinfo("Analysis result", "The system is UNSAFE. Inspect the unfinished processes.")
        self.show_page("Challenge")
