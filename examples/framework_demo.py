"""Offline framework tracing; no model requests or external trace exporter."""
import argparse
from typing import TypedDict

from traceweaver.capture import Capture


def langgraph_demo(capture):
    from langgraph.graph import END, START, StateGraph

    from traceweaver.langgraph_adapter import LangGraphCapture

    class State(TypedDict):
        value: int

    graph = StateGraph(State)
    graph.add_node("increment", lambda state: {"value": state["value"] + 1})
    graph.add_edge(START, "increment")
    graph.add_edge("increment", END)
    graph.compile().invoke({"value": 1}, config={"callbacks": [LangGraphCapture(capture)]})


def agents_demo(capture):
    from agents import custom_span, function_span, set_trace_processors, trace

    from traceweaver.agents_adapter import AgentsCapture

    set_trace_processors([AgentsCapture(capture)])
    try:
        with trace("synthetic"):
            with custom_span("agent"):
                with function_span("lookup"):
                    pass
    finally:
        set_trace_processors([])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("framework", choices=["langgraph", "agents"])
    parser.add_argument("output")
    args = parser.parse_args()
    capture = Capture()
    (langgraph_demo if args.framework == "langgraph" else agents_demo)(capture)
    capture.write_jsonl(args.output)
    print(f"Captured {len(capture.snapshot())} spans; dropped {capture.dropped}")
