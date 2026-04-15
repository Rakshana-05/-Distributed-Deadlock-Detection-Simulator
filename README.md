# Distributed Deadlock Detection Simulator

A fully working simulation of the **Chandy-Misra-Haas edge-chasing algorithm**
for deadlock detection in distributed systems, with a Streamlit UI.

## Project Structure

```
deadlock-sim/
├── core/
│   ├── process.py          # Process model with state tracking
│   ├── wfg.py              # Wait-For Graph (multi-site aware)
│   ├── edge_chasing.py     # Probe-based deadlock detection
│   └── simpy_env.py        # SimPy time-based simulation
├── visualization/
│   └── plot_wfg.py         # Global + per-site WFG plots
├── app.py                  # Streamlit UI
└── requirements.txt
```

## Features

| Feature | Details |
|---|---|
| Wait-For Graph | Directed graph with multi-site edge tracking |
| Deadlock detection | Chandy-Misra-Haas edge-chasing (probe algorithm) |
| Cycle highlighting | Red nodes + dashed red edges on detected cycles |
| Probe trace table | Full message log with hop path + cycle flag |
| Multi-site view | Per-site subgraph panels |
| SimPy simulation | Time-stamped phase log with inter-site delays |
| Manual edges | Add custom edges via sidebar text area |
| Force cycle toggle | Guarantee at least one deadlock cycle |

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

## How It Works

1. **Generate** — creates N processes across M sites, builds a random Wait-For Graph.
2. **Detect** — runs the edge-chasing algorithm; probe messages chase edges until a cycle is found.
3. **Simulate** — SimPy replays the detection in simulated time, showing each phase with timestamps.
4. **Visualize** — the global WFG and per-site sub-graphs are drawn, with deadlock cycles highlighted.

## Viva Points

- A **cycle** in the WFG ⟺ **deadlock**.
- Edge-chasing sends `probe(initiator, sender, receiver)` messages along WFG edges.
- If a probe returns to its initiator, a deadlock is confirmed.
- SimPy models the **asynchronous delays** of inter-site message passing.
- Resolution: abort the youngest process in the cycle (victim selection).
