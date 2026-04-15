import simpy


class DeadlockSimulation:
    """
    SimPy-based simulation of distributed deadlock detection.

    Models the time-based, asynchronous nature of:
      - Process resource requests
      - Inter-site probe message transmission
      - Detection and resolution phases
    """

    SITE_DELAY = 1      # simulated time units for inter-site message delivery
    LOCAL_DELAY = 0.5   # simulated time units for local operations

    def __init__(self, env: simpy.Environment, detector, processes, wfg):
        self.env = env
        self.detector = detector
        self.processes = processes
        self.wfg = wfg
        self.events = []   # timeline of events for display

    def _log(self, msg: str, level: str = "INFO"):
        ts = round(self.env.now, 2)
        entry = f"[T={ts:>5.1f}]  [{level:<7}]  {msg}"
        self.events.append(entry)
        print(entry)

    def phase_setup(self):
        """Phase 1 — processes request resources and form wait-for edges."""
        self._log("Phase 1: Processes requesting resources...", "SETUP")
        yield self.env.timeout(self.LOCAL_DELAY)

        for node, neighbors in self.wfg.graph.items():
            for nb in neighbors:
                self._log(f"  {node} is now waiting for {nb}", "WAIT")
        yield self.env.timeout(self.LOCAL_DELAY)

    def phase_probe(self):
        """Phase 2 — initiators send probes across sites."""
        self._log("Phase 2: Initiating edge-chasing probes...", "PROBE")
        yield self.env.timeout(self.LOCAL_DELAY)

        for probe in self.detector.probe_log[:10]:   # show first 10 probes
            yield self.env.timeout(self.SITE_DELAY)
            self._log(f"  {probe}", "PROBE")

    def phase_detect(self):
        """Phase 3 — cycles evaluated, deadlock verdict issued."""
        self._log("Phase 3: Evaluating cycles...", "DETECT")
        yield self.env.timeout(self.LOCAL_DELAY)

        deadlocks = self.detector.detected_deadlocks
        if deadlocks:
            self._log(
                f"DEADLOCK DETECTED — {len(deadlocks)} cycle(s) found: "
                + ", ".join(deadlocks),
                "ALERT"
            )
            for initiator, path in self.detector.cycle_paths.items():
                self._log(f"  Cycle: {' → '.join(path)}", "CYCLE")
        else:
            self._log("No deadlock detected — system is healthy.", "OK")

    def phase_resolve(self):
        """Phase 4 — deadlocked processes are aborted / resources released."""
        yield self.env.timeout(self.LOCAL_DELAY)
        deadlocked_nodes = self.detector.get_deadlocked_nodes()

        if deadlocked_nodes:
            self._log("Phase 4: Resolving deadlock (aborting victim processes)...", "RESOLVE")
            for node in deadlocked_nodes:
                yield self.env.timeout(self.LOCAL_DELAY)
                self._log(f"  Aborting {node} — resources released.", "RESOLVE")
        else:
            self._log("Phase 4: No resolution needed.", "OK")

    def run(self):
        """Master generator — runs all phases in sequence."""
        yield self.env.process(self.phase_setup())
        yield self.env.process(self.phase_probe())
        yield self.env.process(self.phase_detect())
        yield self.env.process(self.phase_resolve())
        self._log("Simulation complete.", "DONE")

    def get_timeline(self) -> str:
        return "\n".join(self.events)
