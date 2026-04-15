"""
Distributed Deadlock Detection Simulator
=========================================
Enhanced Streamlit app with:
  - Wait-For Graph construction (random or manual)
  - Chandy-Misra-Haas edge-chasing probe algorithm
  - Multi-site visualization
  - SimPy time-based simulation log
  - Probe message trace table
  - Cycle path highlighting
"""

import random
import simpy
import streamlit as st

from core.process import Process
from core.wfg import WaitForGraph
from core.edge_chasing import EdgeChasing
from core.simpy_env import DeadlockSimulation
from visualization.plot_wfg import draw_wfg, draw_multi_site

# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Deadlock Detector",
    page_icon="⚠️",
    layout="wide",
)

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; }
    .stAlert { border-radius: 10px; }
    code { font-size: 0.85rem; }
    .probe-table td, .probe-table th {
        font-size: 0.8rem;
        padding: 4px 10px;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────
st.title("⚠️ Distributed Deadlock Detection Simulator")
st.caption(
    "Simulates the **Chandy-Misra-Haas** edge-chasing algorithm "
    "on a distributed Wait-For Graph with multi-site support and SimPy timing."
)
st.divider()

# ─────────────────────────────────────────────
# Sidebar — Configuration
# ─────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Configuration")

    num_processes = st.slider("Number of Processes", 3, 10, 5)
    num_sites     = st.slider("Number of Sites", 1, 3, 2)
    edge_density  = st.slider(
        "Edge Density (random edges per process)", 1, 4, 2,
        help="Higher = more wait-for edges, higher chance of cycles."
    )

    force_cycle = st.checkbox(
        "Force a deadlock cycle", value=True,
        help="Guarantees at least one cycle exists in the generated graph."
    )

    st.divider()
    st.subheader("✏️ Manual Edge Override")
    st.caption("Add edges in format `P0,P1` (one per line).")
    manual_edges_raw = st.text_area("Custom edges (optional)", height=100, placeholder="P0,P2\nP2,P0")

    generate = st.button("🔄 Generate Graph", use_container_width=True, type="primary")
    run_btn  = st.button("🚀 Run Detection + Simulation", use_container_width=True)

# ─────────────────────────────────────────────
# Session-state initialisation
# ─────────────────────────────────────────────
if "processes" not in st.session_state:
    st.session_state.processes   = []
    st.session_state.wfg         = WaitForGraph()
    st.session_state.detector    = None
    st.session_state.sim_log     = []
    st.session_state.generated   = False
    st.session_state.ran         = False


# ─────────────────────────────────────────────
# Helper — build graph
# ─────────────────────────────────────────────
def build_graph():
    random.seed()

    processes = [
        Process(i, random.randint(1, num_sites))
        for i in range(num_processes)
    ]

    wfg = WaitForGraph()
    labels = [f"P{p.pid}" for p in processes]
    site_map = {f"P{p.pid}": p.site for p in processes}

    added = set()

    def add(a, b):
        key = (a, b)
        if a != b and key not in added:
            wfg.add_edge(a, b, site=site_map[a])
            p = processes[int(a[1:])]
            p.set_waiting(int(b[1:]))
            added.add(key)

    # Force cycle
    if force_cycle and num_processes >= 2:
        cycle_len = random.randint(2, min(num_processes, 4))
        cycle_nodes = random.sample(labels, cycle_len)
        for i in range(cycle_len):
            add(cycle_nodes[i], cycle_nodes[(i + 1) % cycle_len])

    # Random extra edges
    for _ in range(num_processes * edge_density):
        a, b = random.sample(labels, 2)
        add(a, b)

    # Manual edges
    for line in manual_edges_raw.strip().splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) == 2:
            a, b = parts
            if a in labels and b in labels:
                add(a, b)
            else:
                st.sidebar.warning(f"Skipped invalid edge: {a},{b}")

    # Register site info for all target nodes too
    for node in wfg.get_all_nodes():
        if node not in wfg.site_map:
            idx = int(node[1:]) if node[1:].isdigit() else 0
            wfg.site_map[node] = processes[idx % len(processes)].site

    return processes, wfg


# ─────────────────────────────────────────────
# Generate
# ─────────────────────────────────────────────
if generate or not st.session_state.generated:
    procs, wfg = build_graph()
    st.session_state.processes = procs
    st.session_state.wfg       = wfg
    st.session_state.detector  = None
    st.session_state.sim_log   = []
    st.session_state.ran       = False
    st.session_state.generated = True


# ─────────────────────────────────────────────
# Run detection + simulation
# ─────────────────────────────────────────────
if run_btn and st.session_state.generated:
    wfg = st.session_state.wfg
    procs = st.session_state.processes

    # Edge-chasing
    detector = EdgeChasing(wfg)
    deadlocked = detector.detect_deadlock()
    st.session_state.detector = detector

    # Mark processes
    deadlocked_nodes = detector.get_deadlocked_nodes()
    for p in procs:
        if f"P{p.pid}" in deadlocked_nodes:
            p.set_deadlocked()

    # SimPy simulation
    env = simpy.Environment()
    sim = DeadlockSimulation(env, detector, procs, wfg)
    env.process(sim.run())
    env.run()
    st.session_state.sim_log = sim.events
    st.session_state.ran = True


# ─────────────────────────────────────────────
# Layout — main content
# ─────────────────────────────────────────────
wfg   = st.session_state.wfg
procs = st.session_state.processes
det   = st.session_state.detector

col_left, col_right = st.columns([1.4, 1], gap="large")

# ── Left: Graphs ──────────────────────────────
with col_left:
    deadlocked_nodes  = det.get_deadlocked_nodes() if det else set()
    cycle_paths       = det.cycle_paths if det else {}

    tab_global, tab_site = st.tabs(["🌐 Global WFG", "🏢 Per-Site View"])

    with tab_global:
        fig = draw_wfg(
            wfg,
            deadlock_nodes=deadlocked_nodes,
            cycle_paths=cycle_paths,
            title="Global Wait-For Graph"
        )
        st.pyplot(fig, use_container_width=True)

    with tab_site:
        fig2 = draw_multi_site(wfg, deadlock_nodes=deadlocked_nodes)
        st.pyplot(fig2, use_container_width=True)

# ── Right: Info panels ───────────────────────
with col_right:

    # Result banner
    if st.session_state.ran and det:
        if det.detected_deadlocks:
            st.error(
                f"🔴 **Deadlock detected!**  "
                f"{len(det.detected_deadlocks)} cycle(s) found involving: "
                + ", ".join(sorted(det.get_deadlocked_nodes()))
            )
        else:
            st.success("✅ **No deadlock.** System is healthy.")

    # Processes table
    st.subheader("📌 Processes")
    if procs:
        state_icons = {"free": "🟢", "waiting": "🟡", "deadlocked": "🔴"}
        rows = [
            {
                "Process": f"P{p.pid}",
                "Site": f"S{p.site}",
                "State": f"{state_icons.get(p.state,'')} {p.state}",
                "Waiting for": f"P{p.waiting_for}" if p.waiting_for is not None else "—",
            }
            for p in procs
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    # WFG edges
    st.subheader("🔗 Wait-For Edges")
    edges = wfg.get_edges()
    if edges:
        edge_rows = [{"From": u, "To": v} for u, v in edges]
        st.dataframe(edge_rows, use_container_width=True, hide_index=True)
    else:
        st.caption("No edges in graph.")

    # Cycle paths
    if det and det.cycle_paths:
        st.subheader("🔁 Detected Cycle Paths")
        for initiator, path in det.cycle_paths.items():
            st.code(" → ".join(path), language=None)


# ─────────────────────────────────────────────
# Probe message trace
# ─────────────────────────────────────────────
if st.session_state.ran and det and det.probe_log:
    st.divider()
    st.subheader(f"📡 Probe Message Trace  ({len(det.probe_log)} probes sent)")

    probe_rows = [
        {
            "#": i + 1,
            "Initiator": p.initiator,
            "Sender": p.sender,
            "Receiver": p.receiver,
            "Path so far": " → ".join(p.hops + [p.receiver]),
            "Cycle?": "✅ YES" if p.receiver == p.initiator else "",
        }
        for i, p in enumerate(det.probe_log)
    ]
    st.dataframe(probe_rows, use_container_width=True, hide_index=True, height=240)


# ─────────────────────────────────────────────
# SimPy simulation log
# ─────────────────────────────────────────────
if st.session_state.sim_log:
    st.divider()
    st.subheader("⏱️ SimPy Simulation Timeline")
    log_text = "\n".join(st.session_state.sim_log)
    st.code(log_text, language=None)

