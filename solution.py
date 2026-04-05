import sys
import time
import random
from collections import deque, defaultdict
from typing import Optional

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


class DependencyGraph:
    def __init__(self):
        self._adj: dict[str, list[tuple[str, float]]] = {}

    def add_component(self, name: str) -> None:
        if name not in self._adj:
            self._adj[name] = []

    def add_dependency(self, from_: str, to: str, weight: float = 1.0) -> None:
        self.add_component(from_)
        self.add_component(to)
        self._adj[from_].append((to, weight))

    def components(self) -> list[str]:
        return list(self._adj.keys())

    def neighbors(self, node: str) -> list[tuple[str, float]]:
        return self._adj.get(node, [])

    def is_acyclic(self) -> bool:
        return self.get_topological_order() is not None

    def get_topological_order(self) -> Optional[list[str]]:
        in_degree: dict[str, int] = {v: 0 for v in self._adj}
        for v in self._adj:
            for nb, _ in self._adj[v]:
                in_degree[nb] = in_degree.get(nb, 0) + 1

        queue = deque(v for v, d in in_degree.items() if d == 0)
        order: list[str] = []

        while queue:
            v = queue.popleft()
            order.append(v)
            for nb, _ in self._adj[v]:
                in_degree[nb] -= 1
                if in_degree[nb] == 0:
                    queue.append(nb)

        if len(order) != len(self._adj):
            return None
        return order

    def critical_path(self, start: str) -> tuple[float, list[str]]:
        topo = self.get_topological_order()
        if topo is None:
            return 0.0, []

        dist: dict[str, float] = {v: 0.0 for v in self._adj}
        prev: dict[str, Optional[str]] = {v: None for v in self._adj}
        dist[start] = 0.0

        idx = {v: i for i, v in enumerate(topo)}
        for v in topo[idx.get(start, 0):]:
            for nb, w in self._adj[v]:
                if dist[v] + w > dist[nb]:
                    dist[nb] = dist[v] + w
                    prev[nb] = v

        sink = max(dist, key=lambda x: dist[x])
        path: list[str] = []
        cur: Optional[str] = sink
        while cur is not None:
            path.append(cur)
            cur = prev[cur]
        path.reverse()
        return dist[sink], path


class DependencyAnalyzer:
    def __init__(self, graph: DependencyGraph):
        self.graph = graph
        self._dfs_cache: dict[str, set[str]] = {}

    def find_dependencies_bfs(self, start: str) -> list[list[str]]:
        visited: set[str] = {start}
        current_level = [nb for nb, _ in self.graph.neighbors(start)]
        levels: list[list[str]] = []

        while current_level:
            levels.append(current_level)
            next_level: list[str] = []
            for node in current_level:
                if node not in visited:
                    visited.add(node)
                    for nb, _ in self.graph.neighbors(node):
                        next_level.append(nb)
            current_level = next_level

        return levels

    def find_dependencies_dfs(self, start: str) -> set[str]:
        if start in self._dfs_cache:
            return self._dfs_cache[start]

        visited: set[str] = set()

        def _dfs(node: str) -> None:
            for nb, _ in self.graph.neighbors(node):
                if nb not in visited:
                    visited.add(nb)
                    if nb in self._dfs_cache:
                        visited.update(self._dfs_cache[nb])
                    else:
                        _dfs(nb)

        _dfs(start)
        self._dfs_cache[start] = visited
        return visited


def load_from_dict(data: dict[str, list[str]], weights: Optional[dict[tuple[str, str], float]] = None) -> DependencyGraph:
    g = DependencyGraph()
    for src, deps in data.items():
        g.add_component(src)
        for dep in deps:
            w = weights.get((src, dep), 1.0) if weights else 1.0
            g.add_dependency(src, dep, w)
    return g


def visualize(graph: DependencyGraph, title: str = "Dependency Graph") -> None:
    try:
        import networkx as nx
        import matplotlib.pyplot as plt

        G = nx.DiGraph()
        for v in graph.components():
            for nb, w in graph.neighbors(v):
                G.add_edge(v, nb, weight=w)

        pos = nx.spring_layout(G, seed=42)
        edge_labels = {(u, v): f"{d['weight']}" for u, v, d in G.edges(data=True)}

        plt.figure(figsize=(9, 6))
        plt.title(title)
        nx.draw_networkx(G, pos, node_color="steelblue", node_size=1200,
                         font_color="white", font_size=11, arrows=True,
                         arrowsize=20, edge_color="gray")
        nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=9)
        plt.axis("off")
        plt.tight_layout()
        plt.savefig("c:/Users/Administrator/Desktop/asd/kt2/graph.png", dpi=120)
        plt.close()
        print("  Граф сохранён в kt2/graph.png")
    except ImportError:
        print("  networkx/matplotlib не установлены — визуализация пропущена")


def demo_basic():
    print("=" * 60)
    print("ДЕМОНСТРАЦИЯ ОСНОВНОГО АЛГОРИТМА")
    print("=" * 60)

    data = {
        "A": ["B", "C"],
        "B": ["D"],
        "C": ["D", "E"],
        "E": ["B"],
        "D": [],
    }
    graph = load_from_dict(data)
    analyzer = DependencyAnalyzer(graph)

    order = graph.get_topological_order()
    if order:
        print(f"Топологическая сортировка: {order}")
    else:
        print("Обнаружен цикл — сборка невозможна")

    print(f"\nBFS для 'A': {analyzer.find_dependencies_bfs('A')}")
    print(f"DFS для 'A': {analyzer.find_dependencies_dfs('A')}")

    visualize(graph, "Basic dependency graph")


def demo_cycle():
    print()
    print("=" * 60)
    print("ДЕМОНСТРАЦИЯ ОБНАРУЖЕНИЯ ЦИКЛА")
    print("=" * 60)

    data = {
        "X": ["Y"],
        "Y": ["Z"],
        "Z": ["X"],
    }
    graph = load_from_dict(data)
    order = graph.get_topological_order()
    if order is None:
        print("Обнаружен цикл: X → Y → Z → X")
    else:
        print(f"Порядок сборки: {order}")


def demo_critical_path():
    print()
    print("=" * 60)
    print("КРИТИЧЕСКИЙ ПУТЬ (веса = время сборки)")
    print("=" * 60)

    data = {
        "A": ["B", "C"],
        "B": ["D"],
        "C": ["D"],
        "D": [],
    }
    weights = {
        ("A", "B"): 3.0,
        ("A", "C"): 1.0,
        ("B", "D"): 2.0,
        ("C", "D"): 5.0,
    }
    graph = load_from_dict(data, weights)
    cost, path = graph.critical_path("A")
    print(f"Критический путь: {' → '.join(path)}")
    print(f"Суммарное время:  {cost}")


def benchmark(n: int = 10_000):
    print()
    print("=" * 60)
    print(f"ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ ({n:,} запросов)")
    print("=" * 60)

    rng = random.Random(0)
    nodes = [f"M{i}" for i in range(200)]
    graph = DependencyGraph()
    for node in nodes:
        graph.add_component(node)
    for i, node in enumerate(nodes):
        for _ in range(rng.randint(1, 3)):
            j = rng.randint(i + 1, len(nodes) - 1) if i < len(nodes) - 1 else i
            graph.add_dependency(node, nodes[j])

    analyzer = DependencyAnalyzer(graph)

    t0 = time.perf_counter()
    for _ in range(n):
        start = rng.choice(nodes)
        analyzer.find_dependencies_bfs(start)
    bfs_time = time.perf_counter() - t0

    analyzer._dfs_cache.clear()
    t1 = time.perf_counter()
    for _ in range(n):
        start = rng.choice(nodes)
        analyzer.find_dependencies_dfs(start)
    dfs_time = time.perf_counter() - t1

    t2 = time.perf_counter()
    for _ in range(n):
        graph.get_topological_order()
    topo_time = time.perf_counter() - t2

    print(f"  BFS  {n:,} запросов: {bfs_time * 1000:.1f} мс  ({n / bfs_time:,.0f} req/s)")
    print(f"  DFS  {n:,} запросов: {dfs_time * 1000:.1f} мс  ({n / dfs_time:,.0f} req/s)")
    print(f"  Topo {n:,} запросов: {topo_time * 1000:.1f} мс  ({n / topo_time:,.0f} req/s)")


if __name__ == "__main__":
    demo_basic()
    demo_cycle()
    demo_critical_path()
    benchmark(10_000)
