from .contracts import AgentOutput, EvaluationScore
from typing import Callable


def evaluate_correctness(
    agent_output: AgentOutput,
    expected_answer: str
) -> EvaluationScore:

    # Normalize the actual and expected answers
    actual = agent_output.answer.strip().lower()
    expected = expected_answer.strip().lower()

    # Compare the answers
    is_correct = agent_output.success and actual == expected

    # Generate a standardized evaluation score
    return EvaluationScore(
        run_id=agent_output.run_id,
        metric="exact_match_correctness",
        score=1.0 if is_correct else 0.0,
        reason=(
            "Answer matches expected result"
            if is_correct
            else "Execution failed or answer does not match"
        )
    )


class EvaluationEngine:

    def __init__(self):
        # Store all registered evaluators
        self.evaluators: list[
            Callable[[AgentOutput], EvaluationScore]
        ] = []

    def register(
        self,
        evaluator: Callable[[AgentOutput], EvaluationScore]
    ):
        # Register a new evaluator
        self.evaluators.append(evaluator)

    def evaluate(
        self,
        agent_output: AgentOutput
    ) -> list[EvaluationScore]:

        # Execute all registered evaluators
        results = []

        for evaluator in self.evaluators:
            results.append(evaluator(agent_output))

        return results
