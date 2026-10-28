from starlette.middleware.base import BaseHTTPMiddleware
from opentelemetry import trace

class TraceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        tracer = trace.get_tracer(__name__)
        with tracer.start_as_current_span(f"{request.method} {request.url.path}") as span:
            span.set_attribute("http.client_ip", request.client.host if request.client else "")
            span.set_attribute("http.user_agent", request.headers.get("user-agent",""))
            response = await call_next(request)
            span.set_attribute("http.status_code", response.status_code)
            return response
