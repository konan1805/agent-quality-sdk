from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace.export import (
    SimpleSpanProcessor,
    ConsoleSpanExporter
)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
    OTLPSpanExporter
)


def configure_tracing(
    service_name: str,
    phoenix_endpoint: str | None = None
):
    # Identify the application and Phoenix project
    resource = Resource.create({
        "service.name": service_name,
        "openinference.project.name": service_name
    })

    # Create the tracer provider
    provider = TracerProvider(resource=resource)

    # Send spans to the console
    provider.add_span_processor(
        SimpleSpanProcessor(ConsoleSpanExporter())
    )

    # Send spans to Phoenix if configured
    if phoenix_endpoint:
        phoenix_exporter = OTLPSpanExporter(
            endpoint=phoenix_endpoint
        )

        provider.add_span_processor(
            SimpleSpanProcessor(phoenix_exporter)
        )

    # Register the global tracer provider
    trace.set_tracer_provider(provider)