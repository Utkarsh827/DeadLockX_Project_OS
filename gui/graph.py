"""Interactive presentation of the existing resource-allocation model.

The graph only reads Simulator data. Node movement is local presentation state;
allocation, request, detection and recovery behavior remain in the core modules.
"""

import tkinter as tk
from tkinter import ttk

from .theme import (
    BG, PANEL, PANEL_2, BORDER, TEXT, MUTED, CYAN, GREEN,
    RED, RED_DARK, YELLOW,
)


class ResourceGraph(tk.Frame):
    """Scrollable, selectable and draggable resource-class allocation graph."""

    def __init__(self, parent, simulator, **kwargs):
        kwargs.setdefault("bg", PANEL)
        super().__init__(parent, **kwargs)
        self.sim = simulator
        self.selected_node = None
        self._manual_positions = {}
        self._positions = {}
        self._resize_job = None
        self._drag_origin = None
        self._virtual_width = 740
        self._virtual_height = 390

        toolbar = tk.Frame(self, bg=PANEL)
        toolbar.pack(fill="x", padx=16, pady=(2, 12))
        self.summary = tk.Label(
            toolbar, text="", bg=PANEL, fg=MUTED,
            font=("Consolas", 9), anchor="w",
        )
        self.summary.pack(side="left", fill="x", expand=True)
        self._button(toolbar, "Reset layout", self.reset_layout).pack(side="right")
        self._button(toolbar, "Refresh graph", self.refresh).pack(side="right", padx=(0, 8))

        viewport = tk.Frame(self, bg=BG, highlightbackground=BORDER, highlightthickness=1)
        viewport.pack(fill="both", expand=True, padx=16)
        viewport.columnconfigure(0, weight=1)
        viewport.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            viewport, bg=BG, height=440, width=650, borderwidth=0,
            highlightthickness=0, takefocus=True,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self._vertical = ttk.Scrollbar(viewport, orient="vertical", command=self.canvas.yview)
        self._vertical.grid(row=0, column=1, sticky="ns")
        self._horizontal = ttk.Scrollbar(viewport, orient="horizontal", command=self.canvas.xview)
        self._horizontal.grid(row=1, column=0, sticky="ew")
        self.canvas.configure(yscrollcommand=self._vertical.set, xscrollcommand=self._horizontal.set)

        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Motion>", self._on_hover)
        self.canvas.bind("<Escape>", self._clear_selection)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Shift-MouseWheel>", self._on_horizontal_wheel)
        self.canvas.bind("<Button-4>", lambda event: self._wheel_steps(-1))
        self.canvas.bind("<Button-5>", lambda event: self._wheel_steps(1))
        self.bind("<Destroy>", self._on_destroy, add="+")

        legend = tk.Frame(self, bg=PANEL)
        legend.pack(fill="x", padx=16, pady=(9, 10))
        for caption, color, dashed in (("ALLOCATED  R to P", GREEN, False), ("REQUESTED  P to R", RED, True)):
            sample = tk.Canvas(legend, width=192, height=22, bg=PANEL, highlightthickness=0)
            sample.pack(side="left", padx=(0, 9))
            sample.create_line(2, 11, 30, 11, fill=color, width=2, arrow=tk.LAST,
                               dash=(4, 3) if dashed else (), arrowshape=(5, 7, 3))
            sample.create_text(40, 11, text=caption, anchor="w", fill=color,
                               font=("Segoe UI", 8, "bold"))
        tk.Label(
            legend, text="Drag nodes \u00b7 Click to inspect", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8),
        ).pack(side="right")

        inspector = tk.Frame(self, bg=PANEL_2)
        inspector.pack(fill="x", padx=16, pady=(0, 16))
        tk.Frame(inspector, bg=CYAN, width=2).pack(side="left", fill="y")
        body = tk.Frame(inspector, bg=PANEL_2)
        body.pack(fill="x", expand=True, padx=13, pady=10)
        self.inspector_title = tk.StringVar(value="NODE INSPECTOR")
        self.inspector_detail = tk.StringVar(value="Select a process or resource to inspect its live values.")
        tk.Label(
            body, textvariable=self.inspector_title, bg=PANEL_2, fg=CYAN,
            anchor="w", font=("Segoe UI", 8, "bold"),
        ).pack(fill="x")
        self._detail_label = tk.Label(
            body, textvariable=self.inspector_detail, bg=PANEL_2, fg=TEXT,
            justify="left", anchor="w", font=("Consolas", 9), wraplength=700,
        )
        self._detail_label.pack(fill="x", pady=(4, 0))
        body.bind("<Configure>", lambda event: self._detail_label.configure(wraplength=max(180, event.width - 4)))
        self.refresh()

    def _button(self, parent, text, command):
        button = tk.Button(
            parent, text=text, command=command, bg=PANEL_2, fg=TEXT,
            activebackground=BORDER, activeforeground=TEXT, relief="flat",
            borderwidth=0, padx=12, pady=7, font=("Segoe UI", 8, "bold"),
            cursor="hand2", highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=CYAN, takefocus=True,
        )
        button.bind("<Enter>", lambda event: button.configure(bg=BORDER))
        button.bind("<Leave>", lambda event: button.configure(bg=PANEL_2))
        return button

    def refresh(self):
        """Read current simulation values and refresh this presentation."""
        self._active = [
            process for process in self.sim.processes
            if process["state"] not in ("Terminated", "Completed")
        ]
        self._processes = {p["pid"]: p for p in self._active}
        valid = {("process", p["pid"]) for p in self._active}
        valid.update(("resource", i) for i in range(len(self.sim.total)))
        self._manual_positions = {key: pos for key, pos in self._manual_positions.items() if key in valid}
        if self.selected_node not in valid:
            self.selected_node = None
        edge_count = sum(
            bool(amount) for p in self._active for kind in ("allocation", "request")
            for amount in p[kind]
        )
        self.summary.configure(text=f"{len(self._active):02d} PROCESSES   /   {len(self.sim.total):02d} CLASSES   /   {edge_count:02d} EDGES")
        self._draw()
        self._update_inspector()

    def reset_layout(self):
        """Restore the automatic two-lane layout without changing model data."""
        self._manual_positions.clear()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self.refresh()

    def _on_resize(self, event):
        if self._resize_job is not None:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(45, self._finish_resize)

    def _finish_resize(self):
        self._resize_job = None
        if self.winfo_exists():
            self._draw()

    def _on_destroy(self, event):
        if event.widget is self and self._resize_job is not None:
            try:
                self.after_cancel(self._resize_job)
            except tk.TclError:
                pass
            self._resize_job = None

    @staticmethod
    def _tag(key):
        return f"node:{key[0]}:{key[1]}"

    def _node_at(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        for item in reversed(self.canvas.find_overlapping(x - 2, y - 2, x + 2, y + 2)):
            for tag in self.canvas.gettags(item):
                if tag.startswith("node:"):
                    _, kind, number = tag.split(":")
                    return kind, int(number)
        return None

    def _on_press(self, event):
        self.canvas.focus_set()
        self.selected_node = self._node_at(event)
        self._drag_origin = None
        if self.selected_node:
            self._drag_origin = (
                self.canvas.canvasx(event.x), self.canvas.canvasy(event.y),
                self._positions[self.selected_node],
            )
        self._draw()
        self._update_inspector()

    def _on_drag(self, event):
        if self.selected_node is None or self._drag_origin is None:
            return
        start_x, start_y, (node_x, node_y) = self._drag_origin
        margin = 86 if self.selected_node[0] == "resource" else 72
        x = min(self._virtual_width - margin, max(margin, node_x + self.canvas.canvasx(event.x) - start_x))
        y = min(self._virtual_height - 84, max(110, node_y + self.canvas.canvasy(event.y) - start_y))
        self._manual_positions[self.selected_node] = (x, y)
        self.canvas.configure(cursor="fleur")
        self._draw()

    def _on_release(self, event):
        self._drag_origin = None
        self.canvas.configure(cursor="hand2" if self._node_at(event) else "")

    def _on_hover(self, event):
        if self._drag_origin is None:
            self.canvas.configure(cursor="hand2" if self._node_at(event) else "")

    def _clear_selection(self, event=None):
        self.selected_node = None
        self._drag_origin = None
        self._draw()
        self._update_inspector()
        return "break"

    def _wheel_steps(self, steps):
        self.canvas.yview_scroll(steps, "units")
        return "break"

    def _on_wheel(self, event):
        return self._wheel_steps(-max(1, abs(event.delta) // 120) if event.delta > 0 else max(1, abs(event.delta) // 120))

    def _on_horizontal_wheel(self, event):
        steps = -max(1, abs(event.delta) // 120) if event.delta > 0 else max(1, abs(event.delta) // 120)
        self.canvas.xview_scroll(steps, "units")
        return "break"

    def _draw(self):
        canvas = self.canvas
        canvas.delete("all")
        width = max(740, canvas.winfo_width())
        height = max(390, canvas.winfo_height(), 100 + max(len(self._active), len(self.sim.total)) * 104)
        self._virtual_width, self._virtual_height = width, height
        canvas.configure(scrollregion=(0, 0, width, height), xscrollincrement=24, yscrollincrement=24)

        # The sparse field and lane rails remain subordinate to the real graph.
        for x in range(230, width - 200, 30):
            for y in range(86, height - 20, 30):
                canvas.create_rectangle(x, y, x + 1, y + 1, fill=PANEL_2, outline="")
        process_x, resource_x = 144, width - 158
        canvas.create_line(24, 62, width - 24, 62, fill=BORDER)
        canvas.create_line(process_x, 82, process_x, height - 24, fill=PANEL_2, dash=(3, 7))
        canvas.create_line(resource_x, 82, resource_x, height - 24, fill=PANEL_2, dash=(3, 7))
        canvas.create_text(process_x, 27, text="PROCESS NODES", fill=CYAN, font=("Segoe UI", 9, "bold"))
        canvas.create_text(process_x, 44, text="ACTIVE WORKLOADS", fill=MUTED, font=("Consolas", 7))
        canvas.create_text(resource_x, 27, text="RESOURCE CLASSES", fill=YELLOW, font=("Segoe UI", 9, "bold"))
        canvas.create_text(resource_x, 44, text="AVAILABLE / TOTAL", fill=MUTED, font=("Consolas", 7))

        self._positions = {}
        for index, process in enumerate(self._active):
            key = ("process", process["pid"])
            y = self._lane_y(index, len(self._active), height)
            x, y = self._manual_positions.get(key, (process_x, y))
            self._positions[key] = (min(width - 72, max(72, x)), min(height - 84, max(110, y)))
        for index in range(len(self.sim.total)):
            key = ("resource", index)
            y = self._lane_y(index, len(self.sim.total), height)
            x, y = self._manual_positions.get(key, (resource_x, y))
            self._positions[key] = (min(width - 86, max(86, x)), min(height - 84, max(110, y)))

        for process_index, process in enumerate(self._active):
            pkey = ("process", process["pid"])
            for resource_index in range(len(self.sim.total)):
                rkey = ("resource", resource_index)
                for field, color, requested in (("allocation", GREEN, False), ("request", RED, True)):
                    amount = process[field][resource_index]
                    if amount:
                        focused = self.selected_node is None or self.selected_node in (pkey, rkey)
                        self._edge(pkey, rkey, amount, color, requested, focused, process_index)

        for process in self._active:
            self._process_node(process)
        for resource_index in range(len(self.sim.total)):
            self._resource_node(resource_index)
        if not self._active:
            canvas.create_text(
                process_x, height / 2, text="NO ACTIVE\nPROCESSES", justify="center",
                fill=MUTED, font=("Segoe UI", 11, "bold"),
            )
            canvas.create_text(
                width / 2, height / 2, text="Create a process to see its resource relationships.",
                width=max(170, width - 420), justify="center", fill=MUTED,
                font=("Segoe UI", 10),
            )

    @staticmethod
    def _lane_y(index, count, height):
        if count <= 1:
            return (height + 44) / 2
        return 114 + index * (height - 210) / (count - 1)

    def _edge(self, pkey, rkey, amount, color, requested, focused, label_slot=0):
        px, py = self._positions[pkey]
        rx, ry = self._positions[rkey]
        direction = 1 if rx >= px else -1
        offset = 9 if requested else -9
        pstart = (px + direction * 31, py + offset)
        rstart = (rx - direction * 73, ry + offset)
        start, end = (pstart, rstart) if requested else (rstart, pstart)
        midpoint_x = (start[0] + end[0]) / 2
        points = []
        for sample in range(29):
            t = sample / 28
            points.extend(self._curve_point(start, end, midpoint_x, t))
        line_color = color if focused else BORDER
        tags = ("edge", "requested" if requested else "allocated", f"edge-p:{pkey[1]}", f"edge-r:{rkey[1]}")
        self.canvas.create_line(
            *points, fill=line_color, width=2 if focused else 1, smooth=True,
            splinesteps=24, arrow=tk.LAST, arrowshape=(9, 11, 4),
            dash=(5, 4) if requested else (), tags=tags,
        )
        # Stagger counts along their own curves. Several edges entering the same
        # resource otherwise stack their chips at an almost identical location.
        t = (0.19, 0.37, 0.75)[label_slot % 3]
        label_x, label_y = self._curve_point(start, end, midpoint_x, t)
        label_y += 11 if requested else -11
        half_width = max(11, 5 + len(str(amount)) * 4)
        self.canvas.create_rectangle(
            label_x - half_width, label_y - 9, label_x + half_width, label_y + 9,
            fill=BG, outline=line_color, tags=tags,
        )
        self.canvas.create_text(
            label_x, label_y, text=str(amount), fill=line_color if focused else MUTED,
            font=("Consolas", 8, "bold"), tags=tags,
        )

    @staticmethod
    def _curve_point(start, end, midpoint_x, t):
        """A cubic path gives count labels the same geometry as their edge."""
        before = 1 - t
        return (
            before ** 3 * start[0] + 3 * before ** 2 * t * midpoint_x
            + 3 * before * t ** 2 * midpoint_x + t ** 3 * end[0],
            before ** 3 * start[1] + 3 * before ** 2 * t * start[1]
            + 3 * before * t ** 2 * end[1] + t ** 3 * end[1],
        )

    def _process_node(self, process):
        key = ("process", process["pid"])
        x, y = self._positions[key]
        tags = ("node", self._tag(key))
        waiting = process["state"] == "Waiting"
        accent = RED if waiting else CYAN
        selected = self.selected_node == key
        if selected:
            self.canvas.create_oval(x - 37, y - 37, x + 37, y + 37, outline=accent, width=1, dash=(2, 3), tags=tags)
        self.canvas.create_oval(
            x - 31, y - 31, x + 31, y + 31,
            fill=RED_DARK if waiting else PANEL_2, outline=accent,
            width=2 if selected else 1, tags=tags,
        )
        self.canvas.create_text(x, y, text=f"P{process['pid']}", fill=TEXT, font=("Consolas", 15, "bold"), tags=tags)
        name = process["name"]
        if len(name) > 20:
            name = name[:19] + "\u2026"
        self.canvas.create_text(x, y + 46, text=name, fill=TEXT, font=("Segoe UI", 9, "bold"), tags=tags)
        self.canvas.create_text(x, y + 61, text=process["state"].upper(), fill=RED if waiting else GREEN, font=("Consolas", 7), tags=tags)

    def _resource_node(self, index):
        key = ("resource", index)
        x, y = self._positions[key]
        tags = ("node", self._tag(key))
        selected = self.selected_node == key
        self.canvas.create_rectangle(
            x - 73, y - 34, x + 73, y + 34,
            fill=PANEL_2, outline=YELLOW if selected else BORDER,
            width=2 if selected else 1, tags=tags,
        )
        self.canvas.create_line(x - 73, y - 34, x - 45, y - 34, fill=YELLOW, width=2, tags=tags)
        self.canvas.create_text(x, y - 12, text=self.sim.resource_names[index], fill=TEXT, font=("Segoe UI", 10, "bold"), tags=tags)
        self.canvas.create_text(
            x, y + 10, text=f"{self.sim.available[index]:02d} / {self.sim.total[index]:02d} FREE",
            fill=YELLOW, font=("Consolas", 10), tags=tags,
        )

    def _update_inspector(self):
        if self.selected_node is None:
            self.inspector_title.set("NODE INSPECTOR")
            self.inspector_detail.set("Select a process or resource to inspect its live values. Esc clears the selection.")
            return
        kind, number = self.selected_node
        if kind == "process":
            process = self._processes.get(number)
            if process is None:
                return
            self.inspector_title.set(f"P{number}  /  {process['name']}  /  {process['state'].upper()}")
            self.inspector_detail.set(
                f"Allocation {process['allocation']}    Maximum {process['maximum']}    "
                f"Request {process['request']}    Priority {process['priority']}"
            )
        else:
            total, free = self.sim.total[number], self.sim.available[number]
            self.inspector_title.set(f"{self.sim.resource_names[number].upper()}  /  RESOURCE CLASS")
            self.inspector_detail.set(
                f"Total {total}    Available {free}    Allocated {total - free}    "
                f"Interchangeable resource instances"
            )
