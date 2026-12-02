from functools import partial

from agent_quality_sdk.instrumentation import (
    trace_agent,
    trace_llm
)

from agent_quality_sdk.exporters import configure_tracing

from agent_quality_sdk.evaluation import (
    EvaluationEngine,
    evaluate_correctness
)

from agent_quality_sdk.contracts import AgentOutput

from agent_quality_sdk.quality_exporter import (
    QualityResultExporter
)


# Configure OpenTelemetry and Phoenix
configure_tracing(
    service_name="consumer-analytics",
    phoenix_endpoint="http://localhost:6006/v1/traces"
)


# Configure the centralized platform exporter
exporter = QualityResultExporter(
    platform_url="http://localhost:8000",
    application_id="consumer-analytics"
)


# Configure the evaluation engine
engine = EvaluationEngine()

engine.register(
    partial(
        evaluate_correctness,
        expected_answer="Coffee sales increased by 15%."
    )
)


# Evaluate and export agent results
def evaluate_output(agent_output: AgentOutput):

    results = engine.evaluate(agent_output)

    for result in results:

        print(result.model_dump_json(indent=4))

        exported = exporter.export(
            agent_output=agent_output,
            evaluation_score=result
        )

        print(f"Export successful: {exported}")


@trace_llm(model="dummy-model")
def call_llm(question: str):

    return "Coffee sales increased by 15%."


@trace_agent(
    agent_id="consumer_insights_agent",
    on_output=evaluate_output
)
def run_agent(question: str):

    return call_llm(question)


if __name__ == "__main__":

    answer = run_agent(
        "How did coffee sales perform last week?"
    )

    print(f"Agent answer: {answer}")