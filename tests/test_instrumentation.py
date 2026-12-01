import pytest

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter
)
from opentelemetry.trace import StatusCode

from agent_quality_sdk import instrumentation
from agent_quality_sdk.instrumentation import trace_agent


@pytest.fixture
def span_exporter(monkeypatch):

    exporter = InMemorySpanExporter()

    provider = TracerProvider()

    provider.add_span_processor(
        SimpleSpanProcessor(exporter)
    )

    monkeypatch.setattr(
        instrumentation,
        "tracer",
        provider.get_tracer(__name__)
    )

    yield exporter

    provider.shutdown()


def test_trace_agent_success(span_exporter):

    @trace_agent(agent_id="consumer_insights_agent")
    def run_agent(question: str):
        return "Coffee sales increased by 15%."

    result = run_agent("How are coffee sales performing?")

    spans = span_exporter.get_finished_spans()

    assert result == "Coffee sales increased by 15%."
    assert len(spans) == 1

    span = spans[0]

    assert span.name == "agent.run"
    assert span.attributes["agent.id"] == "consumer_insights_agent"
    assert span.attributes["agent.run_id"]
    assert span.attributes["agent.success"] is True


def test_trace_agent_failure(span_exporter):

    @trace_agent(agent_id="consumer_insights_agent")
    def run_agent(question: str):
        raise ValueError("Agent execution failed")

    with pytest.raises(ValueError):
        run_agent("How are coffee sales performing?")

    spans = span_exporter.get_finished_spans()

    assert len(spans) == 1

    span = spans[0]

    assert span.attributes["agent.success"] is False
    assert span.attributes["error.type"] == "ValueError"
    assert span.status.status_code == StatusCode.ERROR