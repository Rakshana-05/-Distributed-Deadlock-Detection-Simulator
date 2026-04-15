from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Probe:
    """
    Probe message used in edge-chasing (Chandy-Misra-Haas) algorithm.
    A probe travels along WFG edges to detect cycles (deadlocks).
    """
    initiator: str          # process that started this probe
    sender: str             # last process that forwarded this probe
    receiver: str           # next process to receive this probe
    hops: List[str] = field(default_factory=list)  # full path for tracing

    def forward(self, new_receiver: str) -> "Probe":
        """Create a new forwarded probe."""
        return Probe(
            initiator=self.initiator,
            sender=self.receiver,
            receiver=new_receiver,
            hops=self.hops + [self.receiver],
        )

    def __repr__(self):
        path = " → ".join(self.hops + [self.receiver])
        return f"Probe[{self.initiator}]  {path}"


class EdgeChasing:
    """
    Implements the Chandy-Misra-Haas edge-chasing algorithm
    for deadlock detection in distributed systems.

    Each process Pi in the system initiates a probe (i, i, j)
    for every Pj it is waiting on. If a probe (i, *, i) returns
    to Pi, a cycle — and therefore a deadlock — is detected.
    """

    def __init__(self, wfg):
        self.wfg = wfg
        self.detected_deadlocks: List[str] = []   # initiators in a deadlock cycle
        self.probe_log: List[Probe] = []           # all probes sent (for visualization)
        self.cycle_paths: dict = {}                # initiator -> cycle path

    def detect_deadlock(self) -> List[str]:
        """
        Run full edge-chasing detection.
        Returns list of process labels involved in deadlocks.
        """
        self.detected_deadlocks = []
        self.probe_log = []
        self.cycle_paths = {}

        for node in list(self.wfg.graph.keys()):
            for neighbor in self.wfg.get_neighbors(node):
                probe = Probe(
                    initiator=node,
                    sender=node,
                    receiver=neighbor,
                    hops=[node],
                )
                self._chase(probe, visited=set())

        return list(set(self.detected_deadlocks))

    def _chase(self, probe: Probe, visited: set):
        self.probe_log.append(probe)

        # Cycle detected: probe returned to its initiator
        if probe.receiver == probe.initiator:
            if probe.initiator not in self.detected_deadlocks:
                self.detected_deadlocks.append(probe.initiator)
                self.cycle_paths[probe.initiator] = probe.hops + [probe.receiver]
            return

        # Avoid infinite loops on non-cycle paths
        state_key = (probe.initiator, probe.receiver)
        if state_key in visited:
            return
        visited.add(state_key)

        # Forward probe to all successors of the receiver
        for neighbor in self.wfg.get_neighbors(probe.receiver):
            forwarded = probe.forward(neighbor)
            self._chase(forwarded, visited.copy())

    def get_deadlocked_nodes(self) -> set:
        """Return all nodes that are part of any detected cycle."""
        all_nodes = set()
        for path in self.cycle_paths.values():
            all_nodes.update(path)
        return all_nodes

    def report(self) -> str:
        lines = ["Edge-Chasing Detection Report", "=" * 35]
        if not self.detected_deadlocks:
            lines.append("  ✓  No deadlocks detected.")
        else:
            lines.append(f"  ✗  Deadlock detected! {len(self.detected_deadlocks)} cycle(s) found.\n")
            for initiator, path in self.cycle_paths.items():
                cycle_str = " → ".join(path)
                lines.append(f"  Cycle via {initiator}: {cycle_str}")
        lines.append(f"\n  Total probes sent: {len(self.probe_log)}")
        return "\n".join(lines)
