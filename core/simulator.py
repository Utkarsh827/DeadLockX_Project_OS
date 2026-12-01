from .banker import safety_check, request_check
from .detector import detect_deadlock
from .recovery import choose_victim, release_process
import random


class Simulator:
    def __init__(self, history):
        self.history = history
        self.resource_names = ["CPU", "Memory", "Printer"]
        self.total = [3, 10, 2]
        self.available = self.total[:]
        self.processes = []
        self.next_pid = 0
        self.challenge_score = 0
        self.seed_sample()

    def seed_sample(self):
        samples = [
            ("Browser", [1, 2, 0], [2, 4, 1], [0, 0, 0], 2),
            ("Compiler", [1, 1, 1], [2, 3, 1], [0, 0, 0], 1),
            ("Editor", [0, 2, 0], [1, 3, 1], [0, 0, 0], 1)
        ]
        for name, allocation, maximum, request, priority in samples:
            self.add_process(name, allocation, maximum, request, priority, log=False)
        self.history.add("SYSTEM", "DeadlockX initialized with sample processes.")

    def add_process(self, name, allocation, maximum, request=None, priority=1, log=True):
        request = request or [0] * len(self.total)
        if len(allocation) != len(self.total) or len(maximum) != len(self.total):
            raise ValueError("Each process must have one value per resource type.")
        if any(x < 0 for x in allocation + maximum):
            raise ValueError("Resource values cannot be negative.")
        if any(allocation[i] > maximum[i] for i in range(len(self.total))):
            raise ValueError("Allocation cannot exceed maximum claim.")
        if any(maximum[i] > self.total[i] for i in range(len(self.total))):
            raise ValueError("A process maximum claim cannot exceed the system total for a resource.")
        if any(allocation[i] > self.available[i] for i in range(len(self.total))):
            raise ValueError("Initial allocation exceeds currently available resources.")
        process = {
            "pid": self.next_pid,
            "name": name,
            "allocation": allocation[:],
            "maximum": maximum[:],
            "request": request[:],
            "priority": int(priority),
            "state": "Ready"
        }
        self.next_pid += 1
        self.available = [self.available[i] - allocation[i] for i in range(len(self.total))]
        self.processes.append(process)
        if log:
            self.history.add("PROCESS", f"Created P{process['pid']} ({name}).")
        return process

    def matrices(self):
        active = [p for p in self.processes if p["state"] not in ("Terminated", "Completed")]
        return (
            [p["allocation"][:] for p in active],
            [p["maximum"][:] for p in active],
            [p["request"][:] for p in active],
            active
        )

    def safety(self):
        allocation, maximum, _, active = self.matrices()
        return safety_check(allocation, maximum, self.available)

    def request_resources(self, pid, request):
        process = next((p for p in self.processes if p["pid"] == pid), None)
        if not process or process["state"] == "Terminated":
            raise ValueError("Select an active process.")
        allocation, maximum, _, active = self.matrices()
        index = active.index(process)
        result = request_check(allocation, maximum, self.available, index, request)
        if result["granted"]:
            process["allocation"] = [process["allocation"][i] + request[i] for i in range(len(request))]
            self.available = [self.available[i] - request[i] for i in range(len(request))]
            process["request"] = [0] * len(request)
            process["state"] = "Running"
            self.history.add("GRANT", f"Granted {request} to P{pid} ({process['name']}).")
        else:
            process["request"] = request[:]
            process["state"] = "Waiting"
            self.history.add("DENY", f"Denied request {request} for P{pid}: {result['reason']}")
        return result

    def set_request_for_detection(self, pid, request):
        process = next((p for p in self.processes if p["pid"] == pid), None)
        if not process or process["state"] == "Terminated":
            raise ValueError("Select an active process.")
        process["request"] = request[:]
        process["state"] = "Waiting" if any(request) else "Ready"
        self.history.add("REQUEST", f"P{pid} is requesting {request}.")

    def complete_process(self, pid):
        process = next((p for p in self.processes if p["pid"] == pid), None)
        if not process or process["state"] == "Terminated":
            raise ValueError("Select an active process.")
        self.available = [self.available[i] + process["allocation"][i] for i in range(len(self.total))]
        process["allocation"] = [0] * len(self.total)
        process["request"] = [0] * len(self.total)
        process["state"] = "Completed"
        self.history.add("COMPLETE", f"P{pid} ({process['name']}) completed and released resources.")

    def detection(self):
        allocation, _, request, active = self.matrices()
        result = detect_deadlock(allocation, request, self.available)
        result["processes"] = active
        return result

    def recover(self):
        result = self.detection()
        if not result["deadlock"]:
            return None, result
        victim = choose_victim(result["processes"], result["blocked"])
        released = victim["allocation"][:]
        victim_record = dict(victim)
        victim_record["allocation"] = released[:]
        self.available = [self.available[i] + released[i] for i in range(len(released))]
        victim["allocation"] = [0] * len(released)
        victim["request"] = [0] * len(released)
        victim["state"] = "Terminated"
        self.history.add("RECOVERY", f"Recovery terminated P{victim['pid']} ({victim['name']}) and released {released}.")
        return victim_record, self.detection()

    def random_challenge(self):
        self.processes = []
        self.available = self.total[:]
        self.next_pid = 0
        self.challenge_score = 0
        names = ["Render", "Backup", "Indexer", "Updater"]
        allocations = [[0] * len(self.total) for _ in names]
        for resource_index, total in enumerate(self.total):
            remaining = total
            for process_index in range(len(names)):
                amount = random.randint(0, remaining)
                allocations[process_index][resource_index] = amount
                remaining -= amount
        for i, name in enumerate(names):
            maximum = [random.randint(allocations[i][j], self.total[j]) for j in range(len(self.total))]
            self.add_process(name, allocations[i], maximum, [0] * len(self.total), priority=i + 1, log=False)
        self.history.add("CHALLENGE", "A randomized four-process resource scenario was generated.")
