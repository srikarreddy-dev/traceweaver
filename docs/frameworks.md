# Framework capture (v0.3)

Install `python -m pip install -e ".[frameworks]"`. Run either offline demonstration:

    python examples/framework_demo.py langgraph graph.jsonl
    python examples/framework_demo.py agents agents.jsonl
    traceweaver graph.jsonl

LangGraph uses standard LangChain runnable callbacks (chain, tool, LLM and chat-model start/end/error). It records IDs, parent relationships, timing, status and limited names. A callback handler should be used for a bounded invocation; graph-specific interrupts and resume semantics are not captured. Missing parents can cause incomplete traces. Usage is not extracted from arbitrary LangChain response formats.

OpenAI Agents SDK uses the documented TracingProcessor interface. In a dedicated process call set_trace_processors([AgentsCapture(capture)]) to REPLACE the default external exporter; do not merely add it if local-only tracing is required. Other application integrations may still export data independently. The adapter records completed spans, selected model and usage metadata where present, not full SDK trace envelopes. Response-span usage is not extracted unless exposed in the supported usage dict. The SDK example uses custom/function spans, not a live model.

Capture is bounded in memory and thread-safe, and reports dropped spans. JSONL export is explicit and exclusive-create. It is not durable or complete under crashes, missing callbacks or overflow. Names and selected metadata may still be sensitive; use synthetic content. No promises of compatibility with every framework version.

References: https://openai.github.io/openai-agents-python/ref/tracing/processor_interface/ and https://reference.langchain.com/python/langgraph/callbacks/ .
