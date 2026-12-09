"""Synthetic agent trace via the official OTLP HTTP protobuf exporter."""
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.trace import Status, StatusCode

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(
    OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces")
))
tracer = provider.get_tracer("traceweaver-demo")
try:
    with tracer.start_as_current_span("agent.run"):
        with tracer.start_as_current_span("model.generate") as span:
            span.set_attribute("gen_ai.request.model", "synthetic-model")
            span.set_attribute("gen_ai.usage.input_tokens", 120)
            span.set_attribute("gen_ai.usage.output_tokens", 40)
        with tracer.start_as_current_span("tool.lookup") as span:
            span.set_attribute("gen_ai.tool.name", "lookup")
            span.set_status(Status(StatusCode.ERROR))
finally:
    provider.shutdown()
