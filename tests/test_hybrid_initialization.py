import pytest

from hv5.algorithms import tabu_search, variable_neighborhood_search
from hv5.graph import Graph


@pytest.fixture
def graph():
    return Graph(4, ((0, 1, 3), (1, 2, 2), (2, 3, 4), (0, 3, 1), (0, 2, 2)))


@pytest.mark.parametrize("algorithm", [tabu_search, variable_neighborhood_search])
def test_initial_assignment_is_accepted_and_observed(graph, algorithm):
    initial = [0, 0, 1, 1]
    events = []
    result = algorithm(
        graph,
        initial_assignment=initial,
        progress_callback=events.append,
        seed=17,
    )

    assert len(result) == graph.n
    assert set(result) <= {0, 1}
    assert graph.cut_value(result) >= graph.cut_value(initial)
    assert events
    assert events[0]["step"] == 0
    assert events[0]["best_score"] == graph.cut_value(initial)
    assert all(event["elapsed_ms"] >= 0 for event in events)
    assert all({"step", "elapsed_ms", "best_score"} <= event.keys() for event in events)


@pytest.mark.parametrize("algorithm", [tabu_search, variable_neighborhood_search])
@pytest.mark.parametrize(
    "initial, message",
    [
        ([0, 1], "length"),
        ([0, 1, 0, 2], "0/1"),
        ([0, 1, 0, True], "0/1"),
    ],
)
def test_invalid_initial_assignment_is_rejected(graph, algorithm, initial, message):
    with pytest.raises(ValueError, match=message):
        algorithm(graph, initial_assignment=initial)


@pytest.mark.parametrize("algorithm", [tabu_search, variable_neighborhood_search])
def test_initial_assignment_is_max_cut_only(graph, algorithm):
    with pytest.raises(ValueError, match="only for max_cut"):
        algorithm(graph, problem="mis", initial_assignment=[0, 1, 0, 1])


def test_tabu_and_vns_preserve_legacy_seeded_path(graph):
    # Repeated calls without the new optional arguments remain deterministic.
    assert tabu_search(graph, steps=20, seed=9) == tabu_search(graph, steps=20, seed=9)
    assert variable_neighborhood_search(graph, iterations=3, seed=9) == variable_neighborhood_search(
        graph, iterations=3, seed=9
    )
