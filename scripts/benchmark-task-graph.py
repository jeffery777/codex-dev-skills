"""Benchmark in-memory V2 validation, topology and reachability separately."""
import pathlib
import statistics
import sys
import time
import tracemalloc

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from tests.test_task_graph import fixture, loop_yaml, task_graph


def measure(fn):
    fn()
    times = []
    for _ in range(5):
        start = time.perf_counter()
        fn()
        times.append(round((time.perf_counter() - start) * 1000, 3))
    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"ms": times, "median_ms": statistics.median(times), "peak_bytes": peak}


def run(size):
    doc, manifest = fixture(size)
    definitions = loop_yaml.manifest_definitions(manifest)
    parents, _, order = task_graph.topology(definitions)
    if len(order) != size or len(task_graph.closure(parents, order[-1])) != size - 1:
        raise ValueError("incomplete graph")
    print(size, size - 1, "edges")
    print("manifest", measure(lambda: loop_yaml.manifest_definitions(manifest)))
    print("replay", measure(lambda: loop_yaml.replay_ledger(doc, definitions)))
    print("topology", measure(lambda: task_graph.topology(definitions)))
    print("upstream", measure(lambda: task_graph.closure(parents, order[-1])))


if __name__ == "__main__":
    for n in (100, 1000, 10000):
        run(n)
