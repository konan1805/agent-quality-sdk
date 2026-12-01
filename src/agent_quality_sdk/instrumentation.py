from functools import wraps
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from .contracts import AgentInput, AgentOutput
from inspect import iscoroutinefunction
from typing import Callable
import logging

tracer = trace.get_tracer(__name__)
logger = logging.getLogger(__name__)


def _emit_agent_output(agent_output, on_output):
    if on_output is not None:
        try:
            on_output(agent_output)
        except Exception:
            logger.exception("Agent output callback failed")

def trace_agent(agent_id: str, on_output: Callable[[AgentOutput], None] | None = None):
    def decorator(func):
        @wraps(func)
        def wrapper(question: str, *args, **kwargs):

            agent_input = AgentInput(
                agent_id=agent_id,
                question=question
            )

            with tracer.start_as_current_span(
                "agent.run",
                record_exception=False,
                set_status_on_exception=False
            ) as span:

                span.set_attribute("agent.id", agent_input.agent_id)
                span.set_attribute("agent.run_id", agent_input.run_id)

                context = span.get_span_context()
                trace_id = (
                    format(context.trace_id, "032x")
                    if context.is_valid else None
                )

                try:
                    result = func(question, *args, **kwargs)

                except Exception as exc:
                    agent_output = AgentOutput(
                        agent_id=agent_id,
                        run_id=agent_input.run_id,
                        answer="",
                        success=False,
                        trace_id=trace_id
                    )
                    _emit_agent_output(agent_output, on_output)

                    span.set_attribute("agent.success", agent_output.success)
                    span.set_attribute("error.type", type(exc).__name__)
                    span.set_status(Status(StatusCode.ERROR))
                    raise

                else:
                    agent_output = AgentOutput(
                        agent_id=agent_id,
                        run_id=agent_input.run_id,
                        answer=str(result),
                        success=True,
                        trace_id=trace_id
                    )
                    _emit_agent_output(agent_output, on_output)

                    span.set_attribute("agent.success", agent_output.success)
                    return result

        @wraps(func)
        async def async_wrapper(question: str, *args, **kwargs):

            agent_input = AgentInput(
                agent_id=agent_id,
                question=question
            )

            with tracer.start_as_current_span(
                "agent.run",
                record_exception=False,
                set_status_on_exception=False
            ) as span:

                span.set_attribute("agent.id", agent_input.agent_id)
                span.set_attribute("agent.run_id", agent_input.run_id)

                context = span.get_span_context()
                trace_id = (
                    format(context.trace_id, "032x")
                    if context.is_valid else None
                )

                try:
                    result = await func(question, *args, **kwargs)

                except Exception as exc:
                    agent_output = AgentOutput(
                        agent_id=agent_id,
                        run_id=agent_input.run_id,
                        answer="",
                        success=False,
                        trace_id=trace_id
                    )
                    _emit_agent_output(agent_output, on_output)

                    span.set_attribute("agent.success", False)
                    span.set_attribute("error.type", type(exc).__name__)
                    span.set_status(Status(StatusCode.ERROR))
                    raise

                else:
                    agent_output = AgentOutput(
                        agent_id=agent_id,
                        run_id=agent_input.run_id,
                        answer=str(result),
                        success=True,
                        trace_id=trace_id
                    )
                    _emit_agent_output(agent_output, on_output)

                    span.set_attribute("agent.success", True)
                    return result

        if iscoroutinefunction(func):
            return async_wrapper

        return wrapper

    return decorator


def trace_llm(model: str):
    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            with tracer.start_as_current_span(
                "llm.run",
                record_exception=False,
                set_status_on_exception=False
            ) as span:

                span.set_attribute("llm.model", model)

                try:
                    result = func(*args, **kwargs)

                except Exception as exc:
                    span.set_attribute("llm.success", False)
                    span.set_attribute(
                        "error.type", type(exc).__name__
                    )
                    span.set_status(Status(StatusCode.ERROR))
                    raise

                else:
                    span.set_attribute("llm.success", True)

                    usage = getattr(result, "usage", None)

                    if usage is not None:
                        input_tokens = getattr(
                            usage, "input_tokens",
                            getattr(usage, "prompt_tokens", None)
                        )

                        output_tokens = getattr(
                            usage, "output_tokens",
                            getattr(usage, "completion_tokens", None)
                        )

                        if input_tokens is not None:
                            span.set_attribute(
                                "llm.input_tokens", input_tokens
                            )

                        if output_tokens is not None:
                            span.set_attribute(
                                "llm.output_tokens", output_tokens
                            )

                    return result

        @wraps(func)
        async def async_wrapper(*args, **kwargs):

            with tracer.start_as_current_span(
                "llm.run",
                record_exception=False,
                set_status_on_exception=False
            ) as span:

                span.set_attribute("llm.model", model)

                try:
                    result = await func(*args, **kwargs)

                except Exception as exc:
                    span.set_attribute("llm.success", False)
                    span.set_attribute(
                        "error.type", type(exc).__name__
                    )
                    span.set_status(Status(StatusCode.ERROR))
                    raise

                else:
                    span.set_attribute("llm.success", True)

                    usage = getattr(result, "usage", None)

                    if usage is not None:
                        input_tokens = getattr(
                            usage, "input_tokens",
                            getattr(usage, "prompt_tokens", None)
                        )

                        output_tokens = getattr(
                            usage, "output_tokens",
                            getattr(usage, "completion_tokens", None)
                        )

                        if input_tokens is not None:
                            span.set_attribute(
                                "llm.input_tokens", input_tokens
                            )

                        if output_tokens is not None:
                            span.set_attribute(
                                "llm.output_tokens", output_tokens
                            )

                    return result

        if iscoroutinefunction(func):
            return async_wrapper

        return wrapper

    return decorator


def trace_tool(tool_name: str):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):

            with tracer.start_as_current_span(
                "tool.run",
                record_exception=False,
                set_status_on_exception=False
            ) as span:

                span.set_attribute("tool.name", tool_name)

                try:
                    result = func(*args, **kwargs)

                except Exception as exc:
                    span.set_attribute("tool.success", False)
                    span.set_attribute(
                        "error.type", type(exc).__name__
                    )
                    span.set_status(Status(StatusCode.ERROR))
                    raise

                else:
                    span.set_attribute("tool.success", True)
                    return result

        return wrapper
    return decorator


def trace_retrieval(source: str):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):

            with tracer.start_as_current_span(
                "retrieval.run",
                record_exception=False,
                set_status_on_exception=False
            ) as span:

                span.set_attribute("retrieval.source", source)

                try:
                    result = func(*args, **kwargs)

                except Exception as exc:
                    span.set_attribute("retrieval.success", False)
                    span.set_attribute(
                        "error.type", type(exc).__name__
                    )
                    span.set_status(Status(StatusCode.ERROR))
                    raise

                else:
                    span.set_attribute("retrieval.success", True)

                    if isinstance(result, (list, tuple)):
                        span.set_attribute(
                            "retrieval.result_count", len(result)
                        )

                    return result

        return wrapper
    return decorator
