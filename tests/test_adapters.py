from typing import TypedDict

import pytest

from traceweaver.capture import Capture
from traceweaver.models import Span


def test_capture_bound_and_exclusive_file(tmp_path):
    capture = Capture(1)
    span = Span("t", "s", "test", 1, 2)
    capture.add(span)
    capture.add(span)
    assert capture.snapshot() == [span]
    assert capture.dropped == 1
    path = tmp_path / "capture.jsonl"
    capture.write_jsonl(path)
    with pytest.raises(FileExistsError):
        capture.write_jsonl(path)


def test_real_langgraph():
    from langgraph.graph import END, START, StateGraph

    from traceweaver.langgraph_adapter import LangGraphCapture

    class State(TypedDict):
        value: int

    graph = StateGraph(State)
    graph.add_node("increment", lambda state: {"value": state["value"] + 1})
    graph.add_edge(START, "increment")
    graph.add_edge("increment", END)
    capture = Capture()
    assert graph.compile().invoke({"value": 1}, config={
        "callbacks": [LangGraphCapture(capture)],
    })["value"] == 2
    spans = capture.snapshot()
    assert len(spans) >= 2
    assert len({span.trace_id for span in spans}) == 1
    assert any(span.parent_span_id for span in spans)
    assert capture.dropped == 0


def test_real_agents_sdk():
    from agents import custom_span, function_span, set_trace_processors, trace

    from traceweaver.agents_adapter import AgentsCapture

    capture = Capture()
    set_trace_processors([AgentsCapture(capture)])
    try:
        with trace("synthetic"):
            with custom_span("parent"):
                with function_span("lookup"):
                    pass
    finally:
        set_trace_processors([])
    spans = capture.snapshot()
    assert len(spans) == 2
    root = next(span for span in spans if span.parent_span_id is None)
    child = next(span for span in spans if span.kind == "tool")
    assert child.parent_span_id == root.span_id
    assert child.trace_id == root.trace_id
    assert child.attributes["tool.name"] == "lookup"
    assert capture.dropped == 0
