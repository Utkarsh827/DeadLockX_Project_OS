from pathlib import Path
import tkinter as tk
from database.history import HistoryStore
from core.simulator import Simulator
from gui.dashboard import DeadlockXApp
from gui.theme import BG

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "deadlockx.db"


def main():
    history = HistoryStore(DB_PATH)
    simulator = Simulator(history)
    root = tk.Tk()
    root.configure(bg=BG)
    app = DeadlockXApp(root, simulator, history)

    def close_app():
        history.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close_app)
    root.mainloop()


if __name__ == "__main__":
    main()
