from agent_quality_sdk.contracts import AgentInput, AgentOutput
from agent_quality_sdk.evaluation import evaluate_correctness

agent_input = AgentInput(
    agent_id="consumer_insights_agent",
    question="How are coffee sales performing?"
)

agent_output = AgentOutput(
    agent_id=agent_input.agent_id,
    run_id=agent_input.run_id,
    answer="Coffee sales increased by 15%.",
    success=True
)

evaluation = evaluate_correctness(
    agent_output,
    expected_answer="Coffee sales increased by 15%."
)

print(evaluation.model_dump_json(indent=4))