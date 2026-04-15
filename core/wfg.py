from collections import defaultdict


class WaitForGraph:
    """
    Wait-For Graph (WFG) for deadlock detection.
    Tracks which process is waiting for which, per site.
    """

    def __init__(self):
        self.graph = defaultdict(list)        # node -> [neighbors]
        self.site_map = {}                    # node_label -> site_id

    def add_edge(self, from_p, to_p, site=None):
        if to_p not in self.graph[from_p]:
            self.graph[from_p].append(to_p)
        if site is not None:
            self.site_map[from_p] = site

    def remove_edge(self, from_p, to_p):
        if to_p in self.graph[from_p]:
            self.graph[from_p].remove(to_p)

    def get_edges(self):
        edges = []
        for u in self.graph:
            for v in self.graph[u]:
                edges.append((u, v))
        return edges

    def get_neighbors(self, node):
        return self.graph.get(node, [])

    def get_all_nodes(self):
        nodes = set(self.graph.keys())
        for vs in self.graph.values():
            nodes.update(vs)
        return nodes

    def get_site_edges(self, site_id):
        """Return edges where the source node belongs to a given site."""
        return [
            (u, v)
            for u, v in self.get_edges()
            if self.site_map.get(u) == site_id
        ]

    def summary(self):
        lines = ["Wait-For Graph Summary", "=" * 30]
        for u, vs in self.graph.items():
            for v in vs:
                lines.append(f"  {u}  →  {v}")
        return "\n".join(lines)
