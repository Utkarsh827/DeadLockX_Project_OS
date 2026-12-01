"""Analysis workspaces for the DeadlockX command centre.

All calculations and state changes remain owned by the existing simulator.
These pages arrange its returned data and call the application's existing
callbacks.  Database reads retain the original event windows.
"""

import tkinter as tk

from core.recovery import choose_victim
from .theme import BG, PANEL, PANEL_2, BORDER, TEXT, MUTED, RED, GREEN, YELLOW, CYAN
from .widgets import (
    label, Panel, StatusChip, ActionButton, ResourceMeter, DataTable,
    VectorDisplay, EmptyState,
)


class AnalysisPages:
    """Presentation-only mixin used by the main DeadlockXApp controller."""

    def _analysis_verdict(self, parent, eyebrow, title, detail, accent, tag=""):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        frame.pack(fill="x", pady=(0, 16))
        tk.Frame(frame, bg=accent, width=3).pack(side="left", fill="y")
        body = tk.Frame(frame, bg=PANEL)
        body.pack(fill="both", expand=True, padx=20, pady=20)
        top = tk.Frame(body, bg=PANEL)
        top.pack(fill="x")
        if tag:
            StatusChip(top, tag, accent=accent).pack(side="right", padx=(12, 0))
        label(top, eyebrow.upper(), tone=MUTED, size=8, mono=True).pack(side="left")
        headline = label(body, title, tone=accent, size=23, bold=True, wraplength=730)
        headline.pack(fill="x", pady=(9, 7))
        self.fit_label(headline)
        description = label(body, detail, tone=MUTED, size=10, wraplength=730)
        description.pack(fill="x")
        self.fit_label(description)
        return frame

    def _analysis_timeline(self, parent, events, with_category=True, height=6):
        if not events:
            EmptyState(
                parent, "No events in this view yet",
                "Recorded actions will appear here with their original timestamps.",
            ).pack(fill="x", padx=18, pady=22)
            return None
        if with_category:
            columns = ("Timestamp", "Category", "Event")
            rows = events
            widths = {"Timestamp": 172, "Category": 108, "Event": 490}
        else:
            columns = ("Timestamp", "Event")
            rows = [(timestamp, message) for timestamp, _category, message in events]
            widths = {"Timestamp": 172, "Event": 590}
        table = DataTable(parent, columns, rows, height=min(max(len(rows), 2), height), widths=widths)
        table.pack(fill="x", padx=16, pady=(14, 0))
        detail_frame = tk.Frame(parent, bg=PANEL_2)
        detail_frame.pack(fill="x", padx=16, pady=(10, 16))
        label(detail_frame, "EVENT DETAIL", tone=MUTED, size=8, bold=True).pack(anchor="w", padx=12, pady=(10, 4))
        detail = label(detail_frame, events[0][2], tone=TEXT, size=9, wraplength=720)
        detail.pack(fill="x", padx=12, pady=(0, 11))
        self.fit_label(detail)

        def select_event(_event=None):
            selection = table.tree.selection()
            if selection:
                detail.configure(text=table.tree.item(selection[0], "values")[-1])

        table.tree.bind("<<TreeviewSelect>>", select_event, add="+")
        return table

    def page_banker(self):
        result = self.sim.safety()
        active = self.active_processes()
        color = GREEN if result["safe"] else RED
        summary = tk.Frame(self.content, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        summary.pack(fill="x", pady=(0, 16))
        tk.Frame(summary, bg=color, height=3).pack(fill="x")
        heading = tk.Frame(summary, bg=PANEL)
        heading.pack(fill="x", padx=18, pady=(15, 9))
        label(heading, "BANKER'S ALGORITHM / MAXIMUM-CLAIM ANALYSIS", tone=MUTED, size=8, mono=True).pack(side="left")
        StatusChip(heading, f"{len(active)} active", accent=color).pack(side="right")
        verdict = tk.Frame(summary, bg=PANEL)
        verdict.pack(fill="x", padx=18)
        ActionButton(
            verdict, "Recalculate safety", lambda: self.show_page("Banker Lab"),
            kind="primary", accent=GREEN,
        ).pack(side="right", padx=(15, 0))
        label(verdict, "SAFE STATE" if result["safe"] else "UNSAFE STATE", tone=color, size=23, bold=True).pack(side="left")
        formula = label(summary, "Need = Maximum − Allocation. Safety uses each process's remaining maximum claim.", tone=MUTED, size=10, wraplength=730)
        formula.pack(fill="x", padx=18, pady=(6, 15))
        self.fit_label(formula)
        tk.Frame(summary, bg=BORDER, height=1).pack(fill="x")
        results = tk.Frame(summary, bg=PANEL)
        results.pack(fill="x", padx=18, pady=16)
        results.columnconfigure(0, weight=1, uniform="banker-result")
        results.columnconfigure(1, weight=1, uniform="banker-result")
        VectorDisplay(
            results, self.sim.resource_names, self.sim.available,
            title="Available vector", accent=CYAN,
        ).grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        sequence_area = tk.Frame(results, bg=PANEL)
        sequence_area.grid(row=0, column=1, sticky="nsew", padx=(16, 0))
        label(sequence_area, "SAFE SEQUENCE", tone=MUTED, size=8, bold=True).pack(anchor="w")
        pids = [active[index]["pid"] for index in result["sequence"]] if result["safe"] else []
        flow = self.sequence(
            sequence_area, pids, accent=color,
            empty="No active processes" if result["safe"] else "No complete safe sequence",
        )
        flow.pack_configure(padx=0, pady=(10, 0))
        if result["unfinished"]:
            names = ", ".join(f"P{active[index]['pid']}" for index in result["unfinished"])
            self.note(summary, f"Unable to finish in this analysis: {names}", RED)

        matrix = Panel(
            self.content, "Allocation / Maximum / Need",
            subtitle="Vector order: CPU · Memory · Printer", badge="SAFETY MATRIX", accent=CYAN,
        )
        matrix.pack(fill="x", pady=(0, 16))
        rows = []
        for process in active:
            need = [process["maximum"][j] - process["allocation"][j] for j in range(len(self.sim.total))]
            rows.append((f"P{process['pid']}", process["name"], str(process["allocation"]), str(process["maximum"]), str(need)))
        table = DataTable(
            matrix.body, ("PID", "Process", "Allocation", "Maximum", "Need"), rows,
            height=min(max(len(rows), 3), 8),
            widths={"PID": 60, "Process": 180, "Allocation": 155, "Maximum": 155, "Need": 155},
            stretch={"Process": True, "Allocation": True, "Maximum": True, "Need": True},
        )
        table.pack(fill="x", padx=16, pady=14)
        self.banker_tree = table.tree
        if not active:
            self.note(matrix.body, "There are no active processes. The empty system satisfies the safety check.", GREEN)

        if result["steps"]:
            trace = Panel(
                self.content, "Safety execution trace",
                subtitle="Simulated completion steps returned by the safety algorithm.",
                badge=f"{len(result['steps']):02} STEPS", accent=GREEN,
            )
            trace.pack(fill="x", pady=(0, 16))
            trace_rows = [
                (f"{index + 1:02}", f"P{active[step['process']]['pid']}",
                 str(step["need"]), str(step["work_before"]), str(step["work_after"]))
                for index, step in enumerate(result["steps"])
            ]
            DataTable(
                trace.body, ("Step", "PID", "Need", "Work before", "Work after"), trace_rows,
                height=min(max(len(trace_rows), 2), 6),
                widths={"Step": 70, "PID": 70, "Need": 180, "Work before": 180, "Work after": 180},
                stretch={"Need": True, "Work before": True, "Work after": True},
            ).pack(fill="x", padx=16, pady=14)

    def page_deadlock(self):
        result = self.sim.detection()
        processes = result["processes"]
        blocked_pids = [processes[index]["pid"] for index in result["blocked"]]
        if result["deadlock"]:
            headline, color = "DEADLOCK / BLOCKED SET FOUND", RED
            detail = "Processes unable to finish: " + ", ".join(f"P{pid}" for pid in blocked_pids)
        else:
            headline, color = "NO DEADLOCK DETECTED", GREEN
            detail = "All active processes can complete under the current outstanding requests."
        self._analysis_verdict(
            self.content, "Current-request deadlock analysis", headline, detail,
            color, f"{len(blocked_pids)} blocked",
        )
        self.actions(self.content, [
            ("Refresh detection", lambda: self.show_page("Deadlock Lab"), "primary", GREEN),
            ("Go to recovery", lambda: self.show_page("Recovery"), "secondary", RED),
        ])
        analysis = Panel(self.content, "Detection result", badge="REQUEST MATRIX", accent=color)
        analysis.pack(fill="x", pady=(12, 16))
        analysis_columns = tk.Frame(analysis.body, bg=PANEL)
        analysis_columns.pack(fill="x", padx=18, pady=16)
        analysis_columns.columnconfigure(0, weight=1, uniform="detection-result")
        analysis_columns.columnconfigure(1, weight=1, uniform="detection-result")
        sequence_area = tk.Frame(analysis_columns, bg=PANEL)
        sequence_area.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        label(sequence_area, "COMPLETION ORDER", tone=MUTED, size=8, bold=True).pack(anchor="w")
        flow = self.sequence(
            sequence_area, [processes[index]["pid"] for index in result["completion_sequence"]],
            accent=GREEN, empty="No simulated resource-holding process completions",
        )
        flow.pack_configure(padx=0, pady=(10, 0))
        VectorDisplay(
            analysis_columns, self.sim.resource_names, result["work_after"],
            title="Work vector after simulated completions", accent=CYAN,
        ).grid(row=0, column=1, sticky="nsew", padx=(16, 0))
        if blocked_pids:
            blocked_area = tk.Frame(analysis.body, bg=PANEL)
            blocked_area.pack(fill="x", padx=18, pady=(0, 16))
            label(blocked_area, "BLOCKED PROCESSES", tone=MUTED, size=8, bold=True).pack(anchor="w", pady=(0, 10))
            self.sequence(blocked_area, blocked_pids, accent=RED)
        requests = Panel(
            self.content, "Outstanding requests", subtitle="Allocation and current Request vectors in CPU · Memory · Printer order.",
            badge=f"{len(processes):02} PROCESSES", accent=YELLOW,
        )
        requests.pack(fill="x", pady=(0, 16))
        rows = [
            (f"P{process['pid']}", process["name"], process["state"],
             str(process["allocation"]), str(process["request"]))
            for process in processes
        ]
        DataTable(
            requests.body, ("PID", "Process", "State", "Allocation", "Request"), rows,
            height=min(max(len(rows), 3), 7),
            widths={"PID": 62, "Process": 200, "State": 115, "Allocation": 160, "Request": 160},
            stretch={"Process": True, "Allocation": True, "Request": True},
        ).pack(fill="x", padx=16, pady=14)
        self.note(
            self.content,
            "This detector uses the current Request matrix. It is different from the Banker's safety test, which uses each process's remaining maximum claim.",
            MUTED,
        )

    def page_recovery(self):
        result = self.sim.detection()
        victim = choose_victim(result["processes"], result["blocked"]) if result["deadlock"] else None
        if result["deadlock"]:
            message = "A blocked set exists. Recovery will terminate one victim process and release its allocated resources."
            color = RED
        else:
            message = "No deadlock is currently detected. Create outstanding requests in Process Manager to test recovery."
            color = GREEN
        self._analysis_verdict(
            self.content, "Automated recovery center",
            "RECOVERY REQUIRED" if victim else "SYSTEM CLEAR",
            message, color, f"{len(result['blocked'])} blocked",
        )
        self.actions(self.content, [
            ("Run automatic recovery", self.run_recovery, "danger", RED),
            ("Refresh status", lambda: self.show_page("Recovery"), "secondary", GREEN),
        ])
        preview = Panel(self.content, "Victim selection preview", badge="AUTOMATIC POLICY", accent=RED if victim else CYAN)
        preview.pack(fill="x", pady=(12, 16))
        if victim:
            heading = tk.Frame(preview.body, bg=PANEL)
            heading.pack(fill="x", padx=18, pady=(16, 13))
            StatusChip(heading, f"Priority {victim['priority']}", accent=YELLOW).pack(side="right")
            victim_name = label(heading, f"P{victim['pid']}  /  {victim['name']}", tone=TEXT, size=18, bold=True, wraplength=700)
            victim_name.pack(side="left", fill="x", expand=True, padx=(0, 15))
            self.fit_label(victim_name)
            VectorDisplay(
                preview.body, self.sim.resource_names, victim["allocation"],
                title="Resources to release", accent=YELLOW,
            ).pack(fill="x", padx=18, pady=(0, 16))
            self.note(
                preview.body,
                "The existing policy selects the blocked process holding the most allocated instances; higher numeric priority and then PID break ties. Running recovery applies this selection.",
                MUTED,
            )
        else:
            EmptyState(
                preview.body, "No victim selected",
                "The detector has found no blocked set. No resources are queued for release.",
            ).pack(fill="x", padx=18, pady=24)
        history_panel = Panel(self.content, "Recent recovery events", badge="PERSISTENT HISTORY", accent=YELLOW)
        history_panel.pack(fill="x", pady=(0, 16))
        events = [row for row in self.history.recent(50) if row[1] == "RECOVERY"]
        self._analysis_timeline(history_panel.body, events[:8], with_category=False, height=6)
        self.note(self.content, "Showing up to eight recovery events found in the latest 50 recorded events.", MUTED)

    def page_challenge(self):
        hero = tk.Frame(self.content, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        hero.pack(fill="x", pady=(0, 16))
        top = tk.Frame(hero, bg=PANEL)
        top.pack(fill="x", padx=22, pady=(22, 18))
        top.columnconfigure(0, weight=1)
        top.columnconfigure(1, weight=0)
        title_area = tk.Frame(top, bg=PANEL)
        title_area.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        label(title_area, "DEADLOCKX / CHALLENGE MODE", tone=GREEN, size=8, mono=True).pack(anchor="w")
        title = label(title_area, "CAN YOU KEEP\nTHE SYSTEM SAFE?", size=25, bold=True, wraplength=530)
        title.pack(fill="x", pady=(11, 9))
        self.fit_label(title)
        description = label(
            title_area,
            "Generate a scenario, inspect the resource graph, and make safe allocation decisions.",
            tone=MUTED, size=10, wraplength=520,
        )
        description.pack(fill="x")
        self.fit_label(description)
        score_area = tk.Frame(top, bg=PANEL)
        score_area.grid(row=0, column=1, sticky="ne")
        label(score_area, "CURRENT SCORE", tone=MUTED, size=8, bold=True).pack(anchor="e")
        label(score_area, str(self.sim.challenge_score), tone=YELLOW, size=52, bold=True, mono=True).pack(anchor="e", pady=(1, 0))
        label(score_area, "+10 / SAFE CHECK", tone=YELLOW, size=8, mono=True).pack(anchor="e")
        tk.Frame(hero, bg=BORDER, height=1).pack(fill="x")
        mission = tk.Frame(hero, bg=PANEL)
        mission.pack(fill="x", padx=22, pady=18)
        steps = [
            ("01", "Generate", "Create a four-process scenario."),
            ("02", "Investigate", "Inspect claims and resource edges."),
            ("03", "Validate", "Check a safe state to earn +10."),
        ]
        for index, (number, heading, instruction) in enumerate(steps):
            mission.columnconfigure(index, weight=1, uniform="missions")
            step = tk.Frame(mission, bg=PANEL)
            step.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 16, 0))
            label(step, number, tone=GREEN, size=10, mono=True).pack(anchor="w")
            label(step, heading, size=11, bold=True).pack(anchor="w", pady=(5, 4))
            instruction_label = label(step, instruction, tone=MUTED, size=9, wraplength=260)
            instruction_label.pack(fill="x")
            self.fit_label(instruction_label)
        self.actions(self.content, [
            ("Generate new challenge", self.new_challenge, "primary", GREEN),
            ("Check my system", self.challenge_check, "secondary", YELLOW),
        ])
        self.note(self.content, "Generating a new challenge resets the score. Every safe-system check awards 10 points; an unsafe check does not add points.", MUTED)
        scenario = Panel(
            self.content, "Current working scenario",
            subtitle="The live simulation state, available for inspection across Processes, Banker Lab, and Live Graph.",
            badge=f"{len(self.active_processes()):02} ACTIVE", accent=CYAN,
        )
        scenario.pack(fill="x", pady=(12, 16))
        VectorDisplay(
            scenario.body, self.sim.resource_names, self.sim.available,
            title="Available vector", accent=CYAN,
        ).pack(fill="x", padx=18, pady=16)
        rows = [
            (f"P{process['pid']}", process["name"], process["state"],
             str(process["allocation"]), str(process["maximum"]))
            for process in self.active_processes()
        ]
        DataTable(
            scenario.body, ("PID", "Process", "State", "Allocation", "Maximum"), rows,
            height=min(max(len(rows), 3), 6),
            widths={"PID": 62, "Process": 200, "State": 115, "Allocation": 160, "Maximum": 160},
            stretch={"Process": True, "Allocation": True, "Maximum": True},
        ).pack(fill="x", padx=16, pady=(0, 16))
        self.note(self.content, "Tip: Open Banker Lab for the safe sequence and Live Graph to inspect resource edges.", GREEN)

    def page_analytics(self):
        active = self.active_processes()
        total_slots = sum(self.sim.total)
        used_slots = sum(self.sim.total) - sum(self.sim.available)
        utilization = used_slots / total_slots * 100 if total_slots else 0
        stats = [
            ("Resource utilization", f"{utilization:.1f}%", CYAN, "Allocated instances / total instances"),
            ("Active processes", str(len(active)), GREEN, "Current session"),
            ("Completed processes", str(sum(p["state"] == "Completed" for p in self.sim.processes)), TEXT, "Current session"),
            ("Terminated processes", str(sum(p["state"] == "Terminated" for p in self.sim.processes)), RED, "Current session"),
            ("Total recorded events", str(self.history.count()), YELLOW, "Persistent database"),
            ("Recovery actions", str(self.history.count("RECOVERY")), CYAN, "Persistent database"),
        ]
        metrics = tk.Frame(self.content, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        metrics.pack(fill="x", pady=(0, 16))
        for index, (name, value, accent, detail) in enumerate(stats):
            row, col = divmod(index, 3)
            metrics.columnconfigure(col, weight=1, uniform="analytics")
            cell = tk.Frame(metrics, bg=PANEL)
            cell.grid(row=row, column=col, sticky="nsew")
            if row:
                tk.Frame(cell, bg=BORDER, height=1).pack(fill="x")
            inside = tk.Frame(cell, bg=PANEL)
            inside.pack(fill="both", expand=True, padx=18, pady=16)
            label(inside, name.upper(), tone=MUTED, size=8, bold=True).pack(anchor="w")
            label(inside, value, tone=accent, size=27, bold=True, mono=True).pack(anchor="w", pady=(6, 3))
            detail_label = label(inside, detail, tone=MUTED, size=8, wraplength=240)
            detail_label.pack(fill="x")
            self.fit_label(detail_label)
        distribution = Panel(
            self.content, "Resource distribution", subtitle="Current allocation across the original fixed resource pool.",
            badge="LIVE UTILIZATION", accent=CYAN,
        )
        distribution.pack(fill="x", pady=(0, 16))
        meters = tk.Frame(distribution.body, bg=PANEL)
        meters.pack(fill="x", padx=18, pady=18)
        accents = (CYAN, GREEN, YELLOW)
        for index, name in enumerate(self.sim.resource_names):
            meters.columnconfigure(index, weight=1, uniform="meters")
            ResourceMeter(
                meters, name, self.sim.total[index] - self.sim.available[index], self.sim.total[index],
                accent=accents[index % len(accents)], compact=True,
            ).grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 22, 0))
        events = self.history.recent(12)
        timeline = Panel(
            self.content, "Event timeline", subtitle="Most recent events first. Select a row to read its complete message.",
            badge=f"{len(events):02} EVENTS", accent=YELLOW,
        )
        timeline.pack(fill="x", pady=(0, 16))
        self._analysis_timeline(timeline.body, events, with_category=True, height=7)
