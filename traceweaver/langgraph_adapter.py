"""Optional LangGraph/LangChain runnable callback capture; no content capture."""
from __future__ import annotations

from threading import Lock
from time import time_ns

from langchain_core.callbacks import BaseCallbackHandler

from .capture import Capture
from .models import Span


class LangGraphCapture(BaseCallbackHandler):
    """Attach via graph.invoke(..., config={"callbacks": [handler]})."""

    def __init__(self, capture: Capture):
        self.capture = capture
        self._lock = Lock()
        self._active: dict[str, tuple[str, str | None, str, str, int]] = {}

    def _start(self, run_id, parent_run_id, name, kind):
        key = str(run_id)
        parent = str(parent_run_id) if parent_run_id is not None else None
        with self._lock:
            if len(self._active) >= self.capture.limit or key in self._active:
                self.capture.drop()
                return
            trace = self._active[parent][0] if parent in self._active else (parent or key)
            self._active[key] = (trace, parent, str(name)[:256], kind, time_ns())

    def _finish(self, run_id, failed=False):
        key = str(run_id)
        with self._lock:
            active = self._active.pop(key, None)
        if active is None:
            return
        trace, parent, name, kind, start = active
        attributes = {"framework": "langgraph"}
        if kind == "tool":
            attributes["tool.name"] = name
        self.capture.add(Span(trace_id=trace, span_id=key, parent_span_id=parent,
                              name=name, kind=kind, start_ns=start,
                              end_ns=max(start, time_ns()), status="error" if failed else "ok",
                              attributes=attributes))

    def on_chain_start(self, serialized, inputs, *, run_id, parent_run_id=None, **kwargs):
        self._start(run_id, parent_run_id, kwargs.get("name") or "chain", "internal")

    def on_chain_end(self, outputs, *, run_id, **kwargs):
        self._finish(run_id)

    def on_chain_error(self, error, *, run_id, **kwargs):
        self._finish(run_id, True)

    def on_llm_start(self, serialized, prompts, *, run_id, parent_run_id=None, **kwargs):
        self._start(run_id, parent_run_id, "model.generate", "model")

    def on_chat_model_start(self, serialized, messages, *, run_id, parent_run_id=None, **kwargs):
        self._start(run_id, parent_run_id, "model.generate", "model")

    def on_llm_end(self, response, *, run_id, **kwargs):
        self._finish(run_id)

    def on_llm_error(self, error, *, run_id, **kwargs):
        self._finish(run_id, True)

    def on_tool_start(self, serialized, input_str, *, run_id, parent_run_id=None, **kwargs):
        name = (serialized or {}).get("name") or "tool"
        self._start(run_id, parent_run_id, name, "tool")

    def on_tool_end(self, output, *, run_id, **kwargs):
        self._finish(run_id)

    def on_tool_error(self, error, *, run_id, **kwargs):
        self._finish(run_id, True)
