import logging

import httpx

from .contracts import AgentOutput, EvaluationScore


logger = logging.getLogger(__name__)


class QualityResultExporter:

    def __init__(
        self,
        platform_url: str,
        application_id: str,
        timeout: float = 5.0
    ):
        self.platform_url = platform_url.rstrip("/")
        self.application_id = application_id
        self.timeout = timeout

    def export(
        self,
        agent_output: AgentOutput,
        evaluation_score: EvaluationScore
    ) -> bool:

        if agent_output.run_id != evaluation_score.run_id:
            logger.warning(
                "Agent output and evaluation run IDs do not match"
            )
            return False

        payload = {
            "application_id": self.application_id,
            "agent_id": agent_output.agent_id,
            "run_id": agent_output.run_id,
            "trace_id": agent_output.trace_id,
            "metric": evaluation_score.metric,
            "score": evaluation_score.score,
            "reason": evaluation_score.reason
        }

        try:
            response = httpx.post(
                f"{self.platform_url}/quality-results",
                json=payload,
                timeout=self.timeout
            )

            response.raise_for_status()

            logger.info(
                "Quality result exported successfully: %s",
                evaluation_score.metric
            )

            return True

        except httpx.HTTPError as exc:

            logger.warning(
                "Quality result export failed: %s",
                exc
            )

            return False