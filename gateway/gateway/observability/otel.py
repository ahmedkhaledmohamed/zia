import os
from opentelemetry import trace
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

def setup_tracing():
    if os.getenv("OTEL_ENABLE","true").lower() != "true":
        return
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    svc = os.getenv("OTEL_SERVICE_NAME","parenting-assistant-api")
    headers = {}
    if os.getenv("OTEL_EXPORT_HEADERS"):
        for kv in os.getenv("OTEL_EXPORT_HEADERS").split(","):
            if "=" in kv:
                k,v = kv.split("=",1); headers[k.strip()] = v.strip()
    resource = Resource.create({SERVICE_NAME: svc, "deployment.environment": os.getenv("OTEL_SERVICE_ENV","dev")})
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=endpoint, headers=headers) if endpoint else OTLPSpanExporter()
    processor = BatchSpanProcessor(exporter)
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
