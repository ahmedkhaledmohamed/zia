from contextlib import asynccontextmanager, contextmanager
from opentelemetry import trace

@contextmanager
def span(name: str, **attrs):
    tracer = trace.get_tracer(__name__)
    with tracer.start_as_current_span(name) as sp:
        for k,v in attrs.items(): sp.set_attribute(k,str(v))
        yield sp

@asynccontextmanager
async def aspan(name: str, **attrs):
    tracer = trace.get_tracer(__name__)
    with tracer.start_as_current_span(name) as sp:
        for k,v in attrs.items(): sp.set_attribute(k,str(v))
        yield sp
