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


# Configure console and Phoenix tracing
configure_tracing(
    service_name="consumer-analytics",
    phoenix_endpoint="http://localhost:6006/v1/traces"
)


# Initialize the centralized evaluation engine
engine = EvaluationEngine()


# Register the correctness evaluator
engine.register(
    partial(
        evaluate_correctness,
        expected_answer="Coffee sales increased by 15%."
    )
)


# Execute all registered evaluators
def evaluate_output(agent_output):

    results = engine.evaluate(agent_output)

    for result in results:
        print(result.model_dump_json(indent=4))


# Instrument the LLM call
@trace_llm(model="dummy-model")
def call_llm(question: str):
    return "Coffee sales increased by 15%."


# Instrument the agent and enable evaluation
@trace_agent(
    agent_id="consumer_insights_agent",
    on_output=evaluate_output
)
def run_agent(question: str):
    return call_llm(question)


# Execute the demo agent
if __name__ == "__main__":
    result = run_agent(
        "How are coffee sales performing?"
    )

    print(result)