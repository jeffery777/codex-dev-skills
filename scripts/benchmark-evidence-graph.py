"""Measure construction, assessment and indexed reachability without disk I/O."""
import pathlib
import sys
import time
import statistics
import tracemalloc

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from tests.test_evidence_graph import bundle, eg, node
from evidence_assessment import assess


def measure(fn):
    fn()
    times = []
    for _ in range(5):
        start = time.perf_counter()
        fn()
        times.append((time.perf_counter() - start) * 1000)
    tracemalloc.start()
    fn()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return round(statistics.median(times), 3), peak


def run(size, count):
    data = bundle()
    for i in range(size):
        node(data, f"n{i}", "task")
    for step in range(1, size):
        for i in range(step, size):
            data["edges"].append([f"n{i}", "depends_on", f"n{i-step}"])
            if len(data["edges"]) == count:
                break
        if len(data["edges"]) == count:
            break
    graph = eg.Graph(data)
    start = f"n{size-1}"
    if len(graph.reachable(start)) != size - 1 or len(graph.edges) != count:
        raise ValueError("incomplete result")
    print(size, count, measure(lambda: eg.Graph(data)), measure(lambda: assess(graph)),
          measure(lambda: graph.reachable(start)), flush=True)


if __name__ == "__main__":
    for n, m in ((100, 500), (1000, 5000), (10000, 100000)):
        run(n, m)
