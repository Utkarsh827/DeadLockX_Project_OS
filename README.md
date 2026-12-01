# DEADLOCKX — Neural Command Center

A redesigned Python/Tkinter resource-management and deadlock-simulation desktop application. This premium edition updates the presentation of the original Ultimate-DeadlockX project while retaining its simulation engine, algorithms, process data structures, SQLite event storage, and challenge scoring.

## Start the application

Open a terminal **inside this project folder** and run:

```bash
python main.py
```

On systems where Python 3 is named `python3`, use `python3 main.py`.

### Requirements

- Python **3.10 or newer**.
- Tkinter and a graphical desktop session.
- Windows, macOS, or Linux with a working Tk installation.
- **No third-party Python packages are required.** All application modules use the Python standard library.

Tkinter is normally included with the standard Windows Python installer. On Linux, install your distribution's Python Tk package if necessary (for example, `python3-tk` on Debian/Ubuntu). On macOS, use a Python distribution with Tk support. `python -m tkinter` opens a small test window and confirms the desktop installation.

The interface requests the original **Segoe UI** and **Consolas** families. Windows generally supplies both. On a system without those fonts, Tk uses that system's installed font fallback; the application does not download or bundle proprietary fonts.

The initial window adapts to the desktop, up to 1440 × 880. The minimum window is 1040 × 680. Longer pages scroll vertically; tables have independent horizontal and vertical scrollbars so values remain readable in smaller windows.

## The nine workspaces

| Section | Available tools and redesigned presentation |
| --- | --- |
| **Overview** | Unified process/resource/safety/deadlock telemetry, the complete process snapshot, resource availability meters, New Process, Run Safety Check, and Open Deadlock Lab. |
| **Processes** | Selectable process registry, state-aware rows, selected-process inspection, creation, resource requests, process completion, and outstanding detection requests. |
| **Resources** | CPU, Memory, and Printer allocation gauges, original free/total/utilization values, and a ledger of actual active-process holdings. |
| **Banker Lab** | Safe/unsafe verdict, Available vector, safe sequence, Allocation/Maximum/Need matrix, Recalculate safety, and the algorithm's existing execution-step data. |
| **Live Graph** | A real interactive resource-class graph with directed allocation/request edges, instance counts, node inspection, dragging, scrolling, refresh, and layout reset. |
| **Deadlock Lab** | Current-request detection, blocked processes, completion order, final Work vector, actual outstanding requests, Refresh detection, and Go to recovery. |
| **Recovery** | Original automatic recovery policy, read-only victim preview, resources to release, Run automatic recovery, Refresh status, and actual recovery history. |
| **Challenge** | Generate new challenge, Check my system, the original score, clear instructions, and the current scenario's actual process and resource values. |
| **Analytics** | The same six original statistics, current resource allocation meters, and the original recent-event timeline with a full-message inspector. |

### Everyday workflow

1. Inspect the seeded Browser, Compiler, and Editor processes in **Overview**.
2. In **Processes**, create a process or select a row. Input resource vectors in **CPU / Memory / Printer** order. Both spaces and commas are accepted, just as before.
3. Use **Request Resources** to apply the original Banker's request checks. **Complete Selected** releases that process's allocation.
4. Open **Banker Lab** to read the safety result, safe sequence, matrices, and simulated completion trace.
5. Use **Set Detection Request** in Processes to model an outstanding request. Then examine **Live Graph** and **Deadlock Lab**.
6. If a blocked set is detected, open **Recovery** to inspect the original policy's selected victim and run automatic recovery.
7. Open **Analytics** to inspect the persistent event timeline. Select an event row to read its complete message.

### Graph controls

- **Click a node:** inspect the process or resource class and highlight its connected edges.
- **Drag a node:** change its visual position. This never changes simulation data.
- **Escape:** clear the selection.
- **Refresh graph:** read and redraw the current model.
- **Reset layout:** restore the automatic arrangement.
- **Mouse wheel / scrollbars:** explore large graphs; Shift + mouse wheel scrolls horizontally where the platform delivers that event.

Green arrows run **resource → process** for allocated instances. Red dashed arrows run **process → resource** for current requests. Edge labels show the original instance counts. Process nodes are circles; resource classes are rectangles. The graph remains a resource-class visualization, rather than drawing each individual resource instance as a separate node.

## Preserved behavior

The original files under `core/` and `database/`, `main.py`, and the original algorithm tests are unchanged. The included `data/deadlockx.db` is byte-for-byte identical to the uploaded database. No verification events were written into the delivered database.

- The fixed resource pool remains **3 CPU tokens, 10 Memory units, and 2 Printer devices**.
- Banker's safety check uses the remaining declared maximum claim: **Need = Maximum − Allocation**.
- Deadlock detection uses the **current outstanding Request matrix**. An unsafe state and a detected blocked set are different results.
- Recovery terminates the blocked process with the most allocated instances. Higher numeric priority, then higher PID, break ties. A complex blocked set may require another recovery action.
- Challenge generation creates four processes and resets the score. Each safe-system check adds **10 points**; an unsafe check adds none. Repeated safe checks retain the original scoring behavior.
- The simulation starts with the original sample processes on launch. Process state is held in memory; event history persists in SQLite.
- Analytics retains the original utilization formula and counts. The timeline shows the latest 12 events. Recovery history shows up to eight recovery records found within the latest 50 events.
- Every original action remains connected to its real callback. The new gauges, inspection views, and algorithm trace display real model values; no sample analytics or synthetic historical series were added.

Safety and detection sequences now display the **actual active process PIDs** rather than confusing filtered matrix indices with process IDs. This is a display correction; the algorithm order and calculation results remain unchanged.

## Visual system

The original twelve colors are retained in `gui/theme.py`:

| Role | Color | Role | Color |
| --- | --- | --- | --- |
| Background | `#080b0d` | Primary text | `#edf5f1` |
| Panel | `#111719` | Muted text | `#91a49d` |
| Secondary panel | `#172124` | Border | `#263638` |
| Red | `#f04452` | Dark red | `#64232b` |
| Green | `#28d17c` | Dark green | `#174c35` |
| Yellow | `#f5c451` | Cyan | `#5bd6d0` |

The redesign uses a custom drawn brand mark and navigation icons, a continuous sidebar, fine panel dividers, unified telemetry, monospaced technical values, state colors, keyboard focus cues, subtle hover feedback, and dark input/result dialogs. There are no image assets, web views, external theme packages, or network calls.

## Run the tests

From this folder:

```bash
python -m unittest discover -s tests -v
```

The suite includes the original algorithm tests, simulator/persistence regressions, desktop workflows, application launch/close, and modal dialog checks. Tests use independent temporary databases.

Desktop tests require a working display. In a headless environment they are explicitly skipped, while the algorithm and simulator tests still run. The full suite was also run against an actual Tk window on a Linux X display; see **VERIFICATION.md** for the verified environment, results, and preservation checks.

## Project structure

```text
Ultimate-DeadlockX/
├── main.py                    # Original entry point
├── README.md
├── VERIFICATION.md
├── requirements.txt           # No external Python dependencies
├── core/                      # Original algorithms and simulator, unchanged
│   ├── banker.py
│   ├── detector.py
│   ├── recovery.py
│   └── simulator.py
├── database/
│   └── history.py             # Original SQLite storage, unchanged
├── gui/
│   ├── dashboard.py           # App shell, monitoring pages, original action callbacks
│   ├── theme.py               # Original palette and font-family constants
│   ├── widgets.py             # Shared tables, meters, panels, buttons and input dialog
│   ├── lab_pages.py           # Banker, detection, recovery, challenge and analytics views
│   ├── graph.py               # Interactive Tk Canvas resource graph
│   └── dialogs.py             # Themed result feedback
├── tests/
│   ├── test_algorithms.py     # Original tests, unchanged
│   ├── test_simulator.py
│   ├── test_gui.py
│   └── test_dialogs.py
└── data/
    └── deadlockx.db            # Original uploaded database, unchanged
```

## Platform notes

The delivered application is still a Python/Tkinter desktop program. It requires a graphical session and an installed Tk runtime; it is not a packaged executable. The redesign was exercised on Linux with Python 3.12/Tk 9 and Python 3.13/Tk 8.6; final typography and layout review used the scalable-font Tk 8.6 runtime. Native Windows and macOS execution were not available for this verification. Font rendering and window decorations follow the local operating system.
