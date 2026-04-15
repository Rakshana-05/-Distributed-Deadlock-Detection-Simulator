class Process:
    """Represents a process in the distributed system."""

    STATES = ["free", "waiting", "deadlocked"]

    def __init__(self, pid, site):
        self.pid = pid
        self.site = site
        self.state = "free"
        self.waiting_for = None  # which process this is waiting for



    def set_waiting(self, target_pid):
        self.state = "waiting"
        self.waiting_for = target_pid

    def set_deadlocked(self):
        self.state = "deadlocked"

    def release(self):
        self.state = "free"
        self.waiting_for = None

    def __repr__(self):
        return f"P{self.pid}(S{self.site})[{self.state}]"
