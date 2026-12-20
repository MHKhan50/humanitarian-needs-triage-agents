from reliefmesh_agentbench.benchmark import run_benchmark


def test_benchmark_is_deterministic():
    assert run_benchmark() == run_benchmark()


def test_benchmark_contains_six_cases():
    assert run_benchmark()["scenario_count"] == 6
