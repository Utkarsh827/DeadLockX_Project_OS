"""Small, dependency-free presentation components for the command centre.

These widgets only display values supplied by their caller.  They never alter
simulation state or write to the event database.
"""

import tkinter as tk
from tkinter import ttk

from .theme import (
    BG, PANEL, PANEL_2, BORDER, TEXT, MUTED, RED, RED_DARK,
    GREEN, GREEN_DARK, YELLOW, CYAN, FONT_UI, FONT_MONO,
)


def configure_styles(root):
    """Apply one consistent dark treatment to Tk and ttk widgets."""
    root.option_add("*Font", (FONT_UI, 10))
    root.option_add("*Background", PANEL)
    root.option_add("*Foreground", TEXT)
    root.option_add("*insertBackground", CYAN)
    root.option_add("*selectBackground", GREEN_DARK)
    root.option_add("*selectForeground", TEXT)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "Treeview", background=PANEL, fieldbackground=PANEL,
        foreground=TEXT, rowheight=36, borderwidth=0,
        relief="flat", font=(FONT_MONO, 10),
    )
    style.configure(
        "Treeview.Heading", background=PANEL_2, foreground=MUTED,
        font=(FONT_UI, 8, "bold"), relief="flat", borderwidth=0,
        padding=(10, 10),
    )
    style.map(
        "Treeview", background=[("selected", GREEN_DARK)],
        foreground=[("selected", TEXT)],
        bordercolor=[("focus", BORDER)],
    )
    style.map("Treeview.Heading", background=[("active", PANEL_2)], foreground=[("active", TEXT)])
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    for direction in ("Vertical", "Horizontal"):
        style.configure(
            f"{direction}.TScrollbar", background=BORDER,
            troughcolor=PANEL, bordercolor=PANEL, lightcolor=BORDER,
            darkcolor=BORDER, arrowcolor=MUTED, arrowsize=10,
            gripcount=0, width=10, borderwidth=0,
        )
        style.map(f"{direction}.TScrollbar", background=[("active", MUTED), ("pressed", CYAN)])
    style.configure(
        "TCombobox", fieldbackground=PANEL_2, background=PANEL_2,
        foreground=TEXT, bordercolor=BORDER, arrowcolor=MUTED,
        padding=7,
    )
    style.map("TCombobox", fieldbackground=[("readonly", PANEL_2)], foreground=[("readonly", TEXT)])
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TEntry", fieldbackground=PANEL_2, foreground=TEXT, bordercolor=BORDER, padding=8)
    return style


def _background(parent, supplied=None):
    if supplied is not None:
        return supplied
    try:
        return parent.cget("bg")
    except (tk.TclError, AttributeError):
        return PANEL


def label(parent, text, tone=TEXT, size=10, bold=False, mono=False, bg=None, **kwargs):
    """Create a label without imposing a layout manager on the caller."""
    options = dict(
        text=text, bg=_background(parent, bg), fg=tone,
        font=(FONT_MONO if mono else FONT_UI, size, "bold" if bold else "normal"),
        anchor="w", justify="left", bd=0, padx=0, pady=0,
    )
    options.update(kwargs)
    return tk.Label(parent, **options)


class StatusChip(tk.Frame):
    """Compact status marker with a drawn, font-independent indicator."""

    def __init__(self, parent, text, accent=GREEN, bg=PANEL, **kwargs):
        options = dict(bg=bg, highlightbackground=BORDER, highlightthickness=1, bd=0)
        options.update(kwargs)
        super().__init__(parent, **options)
        self.indicator = tk.Canvas(self, width=9, height=10, bg=bg, highlightthickness=0, bd=0)
        self.indicator.pack(side="left", padx=(9, 6), pady=6)
        self.indicator.create_oval(1, 2, 7, 8, fill=accent, outline="")
        self.text_label = label(self, text.upper(), tone=accent, size=8, bold=True, bg=bg)
        self.text_label.pack(side="left", padx=(0, 10), pady=6)


class Panel(tk.Frame):
    """A fine-lined surface, with a restrained instrument-panel heading."""

    def __init__(self, parent, title, subtitle="", badge="", accent=CYAN, **kwargs):
        options = dict(bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        options.update(kwargs)
        super().__init__(parent, **options)
        surface = self.cget("bg")
        self.header = tk.Frame(self, bg=surface)
        self.header.pack(fill="x", padx=18, pady=(15, 12))
        if badge:
            label(self.header, badge.upper(), tone=accent, size=8, mono=True, bg=surface).pack(side="right", padx=(12, 0))
        heading = tk.Frame(self.header, bg=surface)
        heading.pack(side="left", fill="x", expand=True)
        line = tk.Frame(heading, bg=surface)
        line.pack(fill="x")
        tk.Frame(line, width=3, height=11, bg=accent).pack(side="left", padx=(0, 9))
        title_label = label(line, title.upper(), size=9, bold=True, bg=surface, wraplength=700)
        title_label.pack(side="left", fill="x", expand=True)
        line.bind("<Configure>", lambda e: title_label.configure(wraplength=max(e.width - 12, 60)), add="+")
        if subtitle:
            subtitle_label = label(heading, subtitle, tone=MUTED, size=9, bg=surface, wraplength=720)
            subtitle_label.pack(anchor="w", pady=(5, 0))
            heading.bind("<Configure>", lambda e, w=subtitle_label: w.configure(wraplength=max(e.width, 120)), add="+")
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        self.body = tk.Frame(self, bg=surface)
        self.body.pack(fill="both", expand=True)


class ActionButton(tk.Button):
    """A real Tk button with native keyboard operation and restrained hover."""

    def __init__(self, parent, text, command, kind="secondary", accent=CYAN, **kwargs):
        self.kind = kind
        self.accent = accent
        if kind == "primary":
            base, foreground, edge = accent, BG, accent
            hover, hover_fg = TEXT, BG
        elif kind == "danger":
            base, foreground, edge = RED_DARK, TEXT, RED_DARK
            hover, hover_fg = RED, BG
        elif kind == "ghost":
            base, foreground, edge = _background(parent), MUTED, _background(parent)
            hover, hover_fg = PANEL_2, TEXT
        else:
            base, foreground, edge = PANEL_2, TEXT, BORDER
            hover, hover_fg = PANEL_2, accent
        options = dict(
            text=text, command=command, bg=base, fg=foreground,
            activebackground=hover, activeforeground=hover_fg,
            disabledforeground=MUTED, relief="flat", overrelief="flat",
            bd=0, highlightthickness=1, highlightbackground=edge,
            highlightcolor=accent, font=(FONT_UI, 9, "bold"),
            padx=14, pady=9, cursor="hand2", takefocus=True,
        )
        options.update(kwargs)
        super().__init__(parent, **options)
        self._base = self.cget("bg")
        self._foreground = self.cget("fg")
        self._edge = self.cget("highlightbackground")
        self._hover, self._hover_fg = hover, hover_fg
        self.bind("<Enter>", self._enter, add="+")
        self.bind("<Leave>", self._leave, add="+")
        self.bind("<Return>", self._keyboard_invoke, add="+")

    def _enter(self, _event=None):
        if self.cget("state") != "disabled":
            self.configure(bg=self._hover, fg=self._hover_fg, highlightbackground=self.accent)

    def _leave(self, _event=None):
        self.configure(bg=self._base, fg=self._foreground, highlightbackground=self._edge)

    def _keyboard_invoke(self, _event=None):
        if self.cget("state") != "disabled":
            self.invoke()
        return "break"


class MetricStrip(tk.Frame):
    """One shared telemetry rail instead of unrelated dashboard cards."""

    def __init__(self, parent, items, **kwargs):
        options = dict(bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        options.update(kwargs)
        super().__init__(parent, **options)
        for index, item in enumerate(items):
            self.columnconfigure(index, weight=1, uniform="metrics")
            cell = tk.Frame(self, bg=PANEL)
            cell.grid(row=0, column=index, sticky="nsew")
            if index:
                tk.Frame(cell, bg=BORDER, width=1).pack(side="left", fill="y", pady=17)
            body = tk.Frame(cell, bg=PANEL)
            body.pack(fill="both", expand=True, padx=18, pady=16)
            accent = item.get("accent", CYAN)
            label(body, item["label"].upper(), tone=MUTED, size=8, bold=True).pack(anchor="w")
            value = str(item["value"])
            value_size = 25 if len(value) < 8 else 18
            label(body, value, tone=accent, size=value_size, bold=True, mono=True).pack(anchor="w", pady=(6, 3))
            detail = label(body, item.get("detail", ""), tone=MUTED, size=8, wraplength=180)
            detail.pack(anchor="w")
            body.bind("<Configure>", lambda e, w=detail: w.configure(wraplength=max(e.width, 80)), add="+")


class ResourceMeter(tk.Frame):
    """Segmented allocation meter with values sourced from the simulator."""

    def __init__(self, parent, name, used, total, accent=CYAN, compact=False, **kwargs):
        options = dict(bg=_background(parent), bd=0)
        options.update(kwargs)
        super().__init__(parent, **options)
        self.used = used
        self.total = total
        self.accent = accent
        self.compact = compact
        bg = self.cget("bg")
        top = tk.Frame(self, bg=bg)
        top.pack(fill="x")
        label(top, name, size=10 if compact else 12, bold=True).pack(side="left")
        percent = 100 * used / total if total else 0
        label(top, f"{percent:.0f}%", tone=accent, size=11 if compact else 15, mono=True, bold=True).pack(side="right")
        self.canvas = tk.Canvas(self, height=8 if compact else 12, bg=bg, highlightthickness=0, bd=0)
        self.canvas.pack(fill="x", pady=(9, 8))
        self.canvas.bind("<Configure>", self._draw, add="+")
        bottom = tk.Frame(self, bg=bg)
        bottom.pack(fill="x")
        label(bottom, f"{used} allocated", tone=MUTED, size=8 if compact else 9, mono=True).pack(side="left")
        label(bottom, f"{total - used} / {total} free", tone=TEXT, size=8 if compact else 9, mono=True).pack(side="right")

    def _draw(self, _event=None):
        canvas = self.canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 1)
        height = max(canvas.winfo_height(), 1)
        count = max(8, min(32, int(width / 11)))
        gap = 3
        segment = max((width - gap * (count - 1)) / count, 1)
        ratio = min(max(self.used / self.total if self.total else 0, 0), 1)
        for index in range(count):
            x = index * (segment + gap)
            fill = self.accent if index / count < ratio else BORDER
            canvas.create_rectangle(x, 0, x + segment, height, fill=fill, outline="")


class DataTable(tk.Frame):
    """A selectable Treeview with readable columns and two-axis scrolling.

    `widths` and `stretch` accept either dictionaries keyed by column label or
    sequences in column order.  Existing callback code can use `.tree` directly.
    """

    def __init__(self, parent, columns, rows, height=8, widths=None, stretch=None, **kwargs):
        options = dict(bg=PANEL, bd=0)
        options.update(kwargs)
        super().__init__(parent, **options)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self._columns = tuple(columns)
        self.tree = ttk.Treeview(
            self, columns=columns, show="headings", height=height,
            selectmode="browse", takefocus=True,
        )
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.vertical = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.vertical.grid(row=0, column=1, sticky="ns")
        self.horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.horizontal.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=self.vertical.set, xscrollcommand=self.horizontal.set)
        tk.Frame(self, bg=PANEL, width=10, height=10).grid(row=1, column=1)
        defaults = {
            "PID": 62, "Name": 155, "Process": 155, "State": 105,
            "Allocation": 128, "Maximum": 128, "Request": 128,
            "Need": 128, "Priority": 75, "Time": 165, "Timestamp": 165,
            "Category": 100, "Event": 520, "Message": 520,
        }
        for index, column in enumerate(columns):
            if isinstance(widths, dict):
                width = widths.get(column, defaults.get(column, 110))
            elif widths is not None:
                width = widths[index]
            else:
                width = defaults.get(column, 110)
            if isinstance(stretch, dict):
                can_stretch = stretch.get(column, column in ("Name", "Process", "Event", "Message"))
            elif stretch is not None:
                can_stretch = stretch[index]
            else:
                can_stretch = column in ("Name", "Process", "Event", "Message")
            anchor = "w" if column in ("Name", "Process", "Event", "Message", "Time", "Timestamp", "Category") else "center"
            self.tree.heading(column, text=column.upper(), anchor=anchor)
            self.tree.column(column, width=width, minwidth=max(45, min(width, 80)), stretch=can_stretch, anchor=anchor)
        self.tree.tag_configure("even", background=PANEL)
        self.tree.tag_configure("odd", background=PANEL_2)
        self.tree.tag_configure("waiting", foreground=YELLOW)
        self.tree.tag_configure("terminated", foreground=RED)
        self.tree.tag_configure("completed", foreground=MUTED)
        self.tree.tag_configure("running", foreground=GREEN)
        self.tree.tag_configure("recovery", foreground=RED)
        self.tree.tag_configure("grant", foreground=GREEN)
        self.tree.tag_configure("deny", foreground=YELLOW)
        self.set_rows(rows)

    def set_rows(self, rows):
        """Replace table contents without inventing or transforming cell data."""
        children = self.tree.get_children()
        if children:
            self.tree.delete(*children)
        for index, row in enumerate(rows):
            state_tags = [
                str(value).lower() for column, value in zip(self._columns, row)
                if str(column).lower() in ("state", "category") and str(value).lower() in (
                    "waiting", "terminated", "completed", "running", "recovery", "grant", "deny",
                )
            ]
            self.tree.insert("", "end", values=row, tags=("odd" if index % 2 else "even", *state_tags))


class VectorDisplay(tk.Frame):
    """A labelled CPU / Memory / Printer vector, kept in source order."""

    def __init__(self, parent, names, values, title="", accent=CYAN, **kwargs):
        options = dict(bg=_background(parent), bd=0)
        options.update(kwargs)
        super().__init__(parent, **options)
        bg = self.cget("bg")
        if title:
            label(self, title.upper(), tone=MUTED, size=8, bold=True, bg=bg).pack(anchor="w", pady=(0, 10))
        strip = tk.Frame(self, bg=bg)
        strip.pack(fill="x")
        for index, (name, value) in enumerate(zip(names, values)):
            strip.columnconfigure(index, weight=1, uniform="vector")
            cell = tk.Frame(strip, bg=PANEL_2, highlightbackground=BORDER, highlightthickness=1, bd=0)
            cell.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 6, 0))
            label(cell, str(name).upper(), tone=MUTED, size=8, bg=PANEL_2).pack(anchor="w", padx=12, pady=(9, 2))
            label(cell, str(value), tone=accent, size=20, bold=True, mono=True, bg=PANEL_2).pack(anchor="w", padx=12, pady=(0, 9))


class EmptyState(tk.Frame):
    def __init__(self, parent, title, detail, **kwargs):
        options = dict(bg=_background(parent), bd=0)
        options.update(kwargs)
        super().__init__(parent, **options)
        label(self, title, tone=TEXT, size=11, bold=True).pack(anchor="w", pady=(0, 6))
        description = label(self, detail, tone=MUTED, size=10, wraplength=660)
        description.pack(anchor="w")
        self.bind("<Configure>", lambda e: description.configure(wraplength=max(e.width, 160)), add="+")


def ask_text(parent, title, prompt, initial=""):
    """A modal dark input dialog with the original askstring return contract."""
    dialog = tk.Toplevel(parent)
    dialog.withdraw()
    dialog.title(title)
    dialog.configure(bg=BG)
    dialog.transient(parent)
    dialog.resizable(False, False)
    dialog.result = None
    frame = tk.Frame(dialog, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
    frame.pack(fill="both", expand=True, padx=1, pady=1)
    label(frame, "DEADLOCKX  /  INPUT", tone=CYAN, size=8, mono=True).pack(anchor="w", padx=24, pady=(22, 9))
    label(frame, title, size=18, bold=True).pack(anchor="w", padx=24)
    label(frame, prompt, tone=MUTED, size=10, wraplength=390).pack(anchor="w", padx=24, pady=(10, 14))
    entry = tk.Entry(
        frame, bg=PANEL_2, fg=TEXT, insertbackground=CYAN,
        font=(FONT_MONO, 12), relief="flat", bd=0,
        highlightthickness=1, highlightbackground=BORDER,
        highlightcolor=CYAN, selectbackground=GREEN_DARK,
        selectforeground=TEXT,
    )
    entry.pack(fill="x", padx=24, ipady=10)
    entry.insert(0, initial)
    entry.selection_range(0, "end")
    footer = tk.Frame(frame, bg=PANEL)
    footer.pack(fill="x", padx=24, pady=(20, 24))

    def accept(_event=None):
        dialog.result = entry.get()
        dialog.destroy()

    def cancel(_event=None):
        dialog.destroy()

    ActionButton(footer, "Continue", accept, kind="primary", accent=GREEN).pack(side="right")
    ActionButton(footer, "Cancel", cancel).pack(side="right", padx=(0, 8))
    dialog.bind("<Return>", accept)
    dialog.bind("<Escape>", cancel)
    dialog.protocol("WM_DELETE_WINDOW", cancel)
    dialog.update_idletasks()
    width = 460
    height = dialog.winfo_reqheight()
    x = parent.winfo_rootx() + max((parent.winfo_width() - width) // 2, 0)
    y = parent.winfo_rooty() + max((parent.winfo_height() - height) // 2, 0)
    dialog.geometry(f"{width}x{height}+{x}+{y}")
    dialog.deiconify()
    dialog.wait_visibility()
    dialog.grab_set()
    entry.focus_set()
    parent.wait_window(dialog)
    return dialog.result
