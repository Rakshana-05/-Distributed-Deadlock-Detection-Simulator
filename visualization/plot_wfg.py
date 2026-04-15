import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


SITE_COLORS = ["#4C72B0", "#DD8452", "#55A868", "#C44E52"]


def draw_wfg(wfg, deadlock_nodes=None, cycle_paths=None, title="Wait-For Graph"):
    """
    Draw the Wait-For Graph with:
      - Color-coded nodes by site
      - Red highlight for deadlocked nodes
      - Dashed red edges on detected cycle paths
    """
    G = nx.DiGraph()
    edges = wfg.get_edges()
    G.add_edges_from(edges)

    # Ensure isolated nodes are also drawn
    for node in wfg.get_all_nodes():
        if node not in G:
            G.add_node(node)

    if len(G.nodes) == 0:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.text(0.5, 0.5, "No nodes to display", ha="center", va="center")
        ax.axis("off")
        return fig

    pos = nx.spring_layout(G, seed=42, k=2.5)

    deadlock_nodes = set(deadlock_nodes or [])
    cycle_edges = set()
    if cycle_paths:
        for path in cycle_paths.values():
            for i in range(len(path) - 1):
                cycle_edges.add((path[i], path[i + 1]))

    # Node colors: red if deadlocked, else by site
    node_colors = []
    for node in G.nodes():
        if node in deadlock_nodes:
            node_colors.append("#E05252")
        else:
            site = wfg.site_map.get(node, 1)
            node_colors.append(SITE_COLORS[(site - 1) % len(SITE_COLORS)])

    # Edge colors: dashed red for cycle edges
    normal_edges = [(u, v) for u, v in G.edges() if (u, v) not in cycle_edges]
    cycle_edge_list = [(u, v) for u, v in G.edges() if (u, v) in cycle_edges]

    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor("#0F1117")
    ax.set_facecolor("#0F1117")

    nx.draw_networkx_nodes(
        G, pos,
        node_color=node_colors,
        node_size=900,
        ax=ax,
    )
    nx.draw_networkx_labels(
        G, pos,
        font_color="white",
        font_size=10,
        font_weight="bold",
        ax=ax,
    )

    # Normal edges
    if normal_edges:
        nx.draw_networkx_edges(
            G, pos,
            edgelist=normal_edges,
            edge_color="#888888",
            arrows=True,
            arrowstyle="-|>",
            arrowsize=20,
            width=1.5,
            connectionstyle="arc3,rad=0.1",
            ax=ax,
        )

    # Cycle (deadlock) edges in red dashed
    if cycle_edge_list:
        nx.draw_networkx_edges(
            G, pos,
            edgelist=cycle_edge_list,
            edge_color="#E05252",
            arrows=True,
            arrowstyle="-|>",
            arrowsize=22,
            width=2.5,
            style="dashed",
            connectionstyle="arc3,rad=0.15",
            ax=ax,
        )

    ax.set_title(title, color="white", fontsize=13, pad=12)
    ax.axis("off")

    # Legend
    legend_handles = []
    seen_sites = set(wfg.site_map.values())
    for site in sorted(seen_sites):
        color = SITE_COLORS[(site - 1) % len(SITE_COLORS)]
        legend_handles.append(
            mpatches.Patch(color=color, label=f"Site {site}")
        )
    if deadlock_nodes:
        legend_handles.append(
            mpatches.Patch(color="#E05252", label="Deadlocked")
        )
    if legend_handles:
        ax.legend(
            handles=legend_handles,
            loc="lower left",
            framealpha=0.3,
            facecolor="#1a1a2e",
            edgecolor="#444",
            labelcolor="white",
            fontsize=9,
        )

    plt.tight_layout()
    return fig


def draw_multi_site(wfg, deadlock_nodes=None):
    """Draw one sub-graph per site side by side."""
    sites = sorted(set(wfg.site_map.values()))
    if not sites:
        return draw_wfg(wfg, deadlock_nodes)

    n = len(sites)
    fig, axes = plt.subplots(1, n, figsize=(6 * n, 5))
    if n == 1:
        axes = [axes]
    fig.patch.set_facecolor("#0F1117")

    deadlock_nodes = set(deadlock_nodes or [])

    for ax, site in zip(axes, sites):
        ax.set_facecolor("#0F1117")
        site_nodes = [nd for nd, s in wfg.site_map.items() if s == site]
        G = nx.DiGraph()
        for u, v in wfg.get_edges():
            if u in site_nodes or v in site_nodes:
                G.add_edge(u, v)
        for nd in site_nodes:
            G.add_node(nd)

        if len(G.nodes) == 0:
            ax.text(0.5, 0.5, "Empty", ha="center", va="center", color="white")
            ax.set_title(f"Site {site}", color="white")
            ax.axis("off")
            continue

        pos = nx.spring_layout(G, seed=site * 10, k=2.0)
        colors = [
            "#E05252" if nd in deadlock_nodes
            else SITE_COLORS[(site - 1) % len(SITE_COLORS)]
            for nd in G.nodes()
        ]
        nx.draw_networkx_nodes(G, pos, node_color=colors, node_size=800, ax=ax)
        nx.draw_networkx_labels(G, pos, font_color="white", font_weight="bold", ax=ax)
        nx.draw_networkx_edges(
            G, pos,
            edge_color="#aaaaaa",
            arrows=True,
            arrowstyle="-|>",
            arrowsize=18,
            width=1.5,
            connectionstyle="arc3,rad=0.1",
            ax=ax,
        )
        ax.set_title(f"Site {site}", color="white", fontsize=12)
        ax.axis("off")

    plt.tight_layout()
    return fig
