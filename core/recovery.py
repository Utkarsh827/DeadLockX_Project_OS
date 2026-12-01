def choose_victim(processes, blocked):
    candidates = [processes[i] for i in blocked]
    if not candidates:
        return None
    return max(candidates, key=lambda p: (sum(p["allocation"]), p["priority"], p["pid"]))


def release_process(process):
    released = process["allocation"][:]
    process["allocation"] = [0] * len(released)
    process["request"] = [0] * len(released)
    process["state"] = "Terminated"
    return released
