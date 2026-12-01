# Agent Quality SDK

**A reusable Python SDK for AI agent instrumentation, observability, evaluation, and quality analytics.**

> Development prototype · Initial release target: v0.1.0

## Overview

AI agent applications need more than traditional application monitoring. A successful execution does not necessarily mean that the agent returned a correct, relevant, or grounded answer. Teams also need visibility into how an agent arrived at its response, including its model calls, tool interactions, and retrieval operations.

Agent Quality SDK provides a common instrumentation and evaluation layer that can be integrated into multiple Python-based agent applications. It standardizes execution telemetry and quality results while keeping instrumentation independent of the monitoring backend and application business logic.

The broader vision is an **Agent Quality Platform**: a centralized service that aggregates telemetry and evaluation results across applications, provides quality analytics and dashboards, and enables proactive monitoring and alerting.

## Enterprise architecture

Agent Quality SDK is the shared Python library embedded in each participating agent application. The **Agent Quality Platform** is a proposed centralized service, not a second SDK. It would consume telemetry and shared quality results from applications and coordinate evaluation, monitoring, dashboards, analytics, and alerting across teams.

The following target architecture supports different agent teams, frameworks, and data sources. Python-based integrations are the current focus; other runtime integrations are future work.

![Enterprise agent quality architecture](assets/enterprise-architecture.png)

*Original target architecture: shared instrumentation, offline and online evaluation, common quality results, and a continuous improvement feedback loop.*

```mermaid
flowchart TB
    subgraph APPS[Enterprise AI agents]
        direction LR
        A[Consumer Insights]
        B[Social Listening]
        C[Marketing Analytics]
    end
    A --> SDK
    B --> SDK
    C --> SDK
    subgraph SDK[Agent Quality SDK - shared library]
        direction TB
        I[Instrumentation decorators]
        K[Common trace schema and evaluation contracts]
        E[Pluggable evaluator interfaces]
        I --> K --> E
    end
    SDK --> OFF
    SDK --> ON
    subgraph PLATFORM[Agent Quality Platform - target architecture]
        direction TB
        subgraph EVAL[Evaluation workflows]
            direction LR
            OFF[Offline evaluation<br/>Golden datasets, regression tests, CI/CD gates]
            ON[Online evaluation<br/>Production traces, sampling, monitoring]
        end
        OFF --> Q[Shared quality results and observability]
        ON --> Q
        Q --> P[Arize Phoenix<br/>Agent traces and quality analysis]
        Q --> W[AWS CloudWatch<br/>Operational metrics and alarms]
        Q --> D[Central dashboards and quality analytics]
        D --> F[Feedback loop<br/>Confirmed production failures become regression tests]
        P --> F
        W --> F
        F --> OFF
    end
```

**Implementation boundary:** the consumer insights demo, shared contracts, tracing decorators, OpenTelemetry export to local Phoenix, and the local evaluation engine are implemented in the prototype. Social listening and marketing analytics are illustrative applications. The centralized platform, golden datasets, CI/CD gates, production sampling, shared result ingestion, CloudWatch integration, dashboards, alerts, and feedback loop are target capabilities, not implemented integrations. Phoenix is currently used for tracing; evaluation results are printed locally.

### How the components fit together

| Layer | Responsibility |
| --- | --- |
| Enterprise agent applications | Own the business logic, models, tools, retrieval, and data sources |
| Agent Quality SDK | Instrument execution, normalize contracts, run registered evaluators locally, and export traces |
| Agent Quality Platform (planned) | Centralize evaluation policies, ingest shared results, retain history, analyze trends, and coordinate monitoring and alerts |
| Arize Phoenix | Visualize agent execution and investigate traces; future integration can associate evaluation results with traces |
| AWS CloudWatch (planned) | Track operational metrics and support alarms and notifications |

The SDK can be used independently of the proposed platform. OpenTelemetry and OTLP keep trace export independent of a specific backend.

## Core capabilities

| Capability | Purpose | Status |
| --- | --- | --- |
| Standardized contracts | Consistent agent input, output, and evaluation records | Implemented |
| Agent instrumentation | Capture agent runs, model calls, tools, and retrieval as spans | Implemented; async tool and retrieval support pending |
| Distributed tracing | Correlate parent and child spans through OpenTelemetry | Demonstrated |
| Configurable export | Send traces to the console and optionally to an OTLP endpoint | Demonstrated with local Phoenix |
| Correctness evaluation | Compare an agent answer against an expected reference | Implemented; exact match only |
| Evaluation engine | Register and execute multiple evaluator functions through one interface | Implemented; single evaluator demonstrated |
| Shared quality results | Standardize scores using a common `EvaluationScore` contract | Implemented locally |
| Central quality analytics | Aggregate and compare quality across agents and applications | Planned |
| Dashboards and alerts | Track quality trends and notify owners about regressions | Planned |

## Instrumentation and traceability

The instrumentation layer provides four decorators:

| Decorator | Responsibility |
| --- | --- |
| `trace_agent` | Capture the overall agent execution and correlate it with its run identifier |
| `trace_llm` | Capture model invocation spans |
| `trace_tool` | Capture tool execution spans |
| `trace_retrieval` | Capture retrieval operation spans |

OpenTelemetry propagates trace context so related operations can be reconstructed as an execution hierarchy. An exporter delivers completed spans to a destination without requiring changes to the decorators.


### How our decorators work together

The decorators are defined separately in `instrumentation.py` and wrap their respective functions at runtime. Each instrumented invocation creates a span. When the agent span is active, OpenTelemetry uses its context to associate the instrumented LLM, tool, and retrieval calls with the enclosing execution.

![Decorator workflow showing the agent parent span and LLM and tool child spans](assets/decorator-workflow.png)

*Illustrative consumer insights workflow: generate SQL, execute the query, and generate the final answer. The current demo uses a dummy LLM and does not execute SQL.*

| Identifier | Purpose |
| --- | --- |
| Trace ID | Groups all spans belonging to the same trace |
| Span ID | Uniquely identifies an individual span within its trace |
| Parent span ID | References the parent span in the execution hierarchy; a root span has no parent |
| Agent run ID | Application-level identifier used to correlate agent execution and its evaluation results |

For example, when all three operations in the diagram execute directly inside the active agent span, they share the same trace ID and each has a distinct span ID. Their parent span IDs reference the agent span. The exporter does not establish these relationships; they are established by OpenTelemetry context at span creation.

### Understanding the OpenTelemetry components

The first stage of development used console export to inspect spans locally. The following diagram captures that original learning workflow. The `TracerProvider` is responsible for configuring tracers and span processors; it is not a separate downstream processing stage for each span.

![Original OpenTelemetry console tracing workflow](assets/opentelemetry-components.png)

| Component | Responsibility |
| --- | --- |
| Agent function | Executes application business logic |
| Instrumentation decorator | Wraps the function, starts and closes spans, and records execution metadata |
| TracerProvider | Supplies tracers and configures resources and span processors |
| Tracer | Creates spans and associates them with the active trace context |
| SpanProcessor | Receives span lifecycle notifications and forwards completed spans for export |
| ConsoleSpanExporter | Prints completed spans in the terminal for local debugging |
| OTLPSpanExporter | Transmits completed spans over OTLP/HTTP to Phoenix or another compatible endpoint |
| InMemorySpanExporter | Retains completed spans in process memory for programmatic assertions; optional testing approach, not wired into the current demo |

### Current telemetry export workflow

The prototype now registers a console exporter and, when an endpoint is supplied, a separate OTLP/HTTP exporter. Both use `SimpleSpanProcessor` in the current implementation. The provider configures the tracer and processors; completed spans flow to the processors and their exporters.

```mermaid
flowchart TD
    A[Agent function call] --> D[Instrumentation decorator]
    D --> T[Tracer]
    P[TracerProvider] -. Supplies and configures .-> T
    P -. Configures .-> S1[SimpleSpanProcessor]
    P -. Configures .-> S2[SimpleSpanProcessor - optional]
    T --> S[Completed span]
    S --> S1 --> C[ConsoleSpanExporter] --> V[Terminal]
    S --> S2 --> O[OTLPSpanExporter] --> H[Arize Phoenix]
```

The same instrumentation can therefore support local debugging and visual trace analysis without changing agent business logic. Exporting evaluation scores to Phoenix, batching telemetry for production, and automated in-memory trace assertions remain future work. Evaluation results currently follow the separate `AgentOutput` callback path and are printed to the console.

### Runtime sequence

```mermaid
sequenceDiagram
    participant U as Caller
    participant A as Instrumented agent
    participant L as Instrumented LLM
    participant E as Evaluation engine
    participant O as OpenTelemetry
    participant P as Phoenix
    U->>A: Submit question
    A->>O: Start parent span
    A->>L: Invoke model
    L->>O: Record child span
    O->>P: Export completed child span
    L-->>A: Model answer
    A->>E: AgentOutput callback
    E-->>A: Standardized quality scores
    A->>O: Complete parent span
    O->>P: Export completed parent span
    A-->>U: Original answer
```

In the current synchronous demo, the callback prints evaluation scores to the console. The evaluation scores are not yet published to Phoenix or a central service. Tool and retrieval spans can be added to agent workflows as needed.

Example trace hierarchy for a richer agent workflow:

```text
agent.run
├── llm.run
├── retrieval operation
├── tool operation
└── llm.run
```

The current consumer insights demo contains the parent `agent.run` span and one child `llm.run` span.

## Evaluation framework

The evaluation layer separates **execution success** from **answer quality**. An agent may complete normally and still return a poor answer. A registered evaluator consumes a standardized `AgentOutput` and produces an `EvaluationScore`.

```mermaid
flowchart LR
    A[AgentOutput] --> E[EvaluationEngine]
    E --> C[Exact-match correctness]
    E -. Planned .-> R[Relevance]
    E -. Planned .-> G[Groundedness]
    E -. Planned .-> J[LLM-as-a-judge]
    E -. Planned .-> T[Trajectory and tool-use quality]
    C --> S[Shared EvaluationScore records]
    R -.-> S
    G -.-> S
    J -.-> S
    T -.-> S
```

### Shared quality result

The shared contract makes evaluation results consistent across evaluators and applications. The run ID associates each score with the corresponding agent execution.

```json
{
  "run_id": "6a07210c-9d2b-4d43-a026-1115f75ea291",
  "metric": "exact_match_correctness",
  "score": 1.0,
  "reason": "Answer matches expected result"
}
```

This is an example of the output produced by the current demo. The exact-match evaluator compares normalized strings and checks execution success; it does not establish semantic or factual correctness independently of the supplied reference.

A future centralized result envelope could include application identity, agent version, environment, trace ID, evaluation timestamp, evaluator version, and dataset or experiment identifiers. These additions would support comparisons, reproducibility, and cross-application analytics without changing the core result contract prematurely.

## Offline and online evaluation workflows

A complete quality strategy evaluates agents before release and after deployment. Both workflows should use common evaluator interfaces and shared result contracts so that metrics can be compared consistently.

| | Offline evaluation (target) | Online evaluation (target) |
| --- | --- | --- |
| Input | Golden datasets, reference answers, historical failure cases | Live or sampled production traces and agent outputs |
| Trigger | Development, scheduled regression runs, CI/CD | Production events, sampling policies, scheduled jobs |
| Metrics | Correctness, relevance, groundedness, tool selection, trajectory quality | Quality metrics where evidence is available, plus latency, errors, cost, and reliability |
| Outcome | Compare versions, catch regressions, enforce configured release gates | Detect degradation, investigate traces, and alert responsible teams |

```mermaid
flowchart LR
    A[Golden dataset] --> B[Run candidate agent]
    B --> C[Shared evaluators]
    C --> D[Quality results]
    D --> E{Meets release thresholds?}
    E -->|Yes| F[Eligible for deployment]
    E -->|No| G[Investigate and improve]
    G --> B
```

```mermaid
flowchart LR
    A[Production agent] --> B[SDK instrumentation]
    B --> C[Trace and output sampling]
    C --> D[Online evaluation]
    D --> E[Shared quality results]
    E --> F[Dashboards and alerts]
    F --> G[Review and confirm failure]
    G --> H[Add regression case]
    H --> I[Golden dataset]
```

The offline/online orchestration above is planned. The existing exact-match demo is a building block for offline reference-based testing; it is not a complete offline test harness or production monitoring pipeline. Online correctness will require appropriate reference data or other evidence, and expensive evaluations should be moved off the request path.

## Getting started

### Requirements

- Python version compatible with the repository's `pyproject.toml`
- [uv](https://docs.astral.sh/uv/) for dependency management
- Optional: local [Arize Phoenix](https://arize.com/docs/phoenix) for trace visualization

From the repository root:

```bash
uv sync
```

Start Phoenix in a separate terminal if you want trace visualization:

```bash
uvx arize-phoenix serve
```

Open `http://localhost:6006`. Keep the Phoenix server running while executing the demo.

### Run the examples

```bash
uv run python examples/demo_evaluation.py
uv run python examples/demo_agent.py
```

The first example demonstrates standalone correctness evaluation. The second demonstrates instrumented agent execution, the evaluation callback and centralized evaluator registration within the application, and trace export to the configured destinations.

### Example integration

```python
from functools import partial

from agent_quality_sdk.evaluation import EvaluationEngine, evaluate_correctness
from agent_quality_sdk.exporters import configure_tracing
from agent_quality_sdk.instrumentation import trace_agent, trace_llm

configure_tracing(
    service_name="consumer-analytics",
    phoenix_endpoint="http://localhost:6006/v1/traces",
)

engine = EvaluationEngine()
engine.register(
    partial(
        evaluate_correctness,
        expected_answer="Coffee sales increased by 15%.",
    )
)


def evaluate_output(agent_output):
    for result in engine.evaluate(agent_output):
        print(result.model_dump_json(indent=4))


@trace_llm(model="dummy-model")
def call_llm(question: str):
    return "Coffee sales increased by 15%."


@trace_agent(agent_id="consumer_insights_agent", on_output=evaluate_output)
def run_agent(question: str):
    return call_llm(question)


if __name__ == "__main__":
    print(run_agent("How are coffee sales performing?"))
```

This demo intentionally uses a deterministic dummy model to validate instrumentation and evaluation without paid model calls. For console-only tracing, omit the Phoenix endpoint. The provided `demo_agent.py` configuration expects a running local Phoenix server when that endpoint is enabled.

## Project structure

Core files discussed in the prototype:

```text
agent-quality-sdk/
├── src/agent_quality_sdk/
│   ├── contracts.py          # Standardized data models
│   ├── instrumentation.py    # Tracing decorators
│   ├── exporters.py          # OpenTelemetry configuration
│   └── evaluation.py         # Evaluators and orchestration
├── examples/
│   ├── demo_agent.py
│   └── demo_evaluation.py
├── assets/
│   ├── enterprise-architecture.png
│   ├── decorator-workflow.png
│   └── opentelemetry-components.png
├── pyproject.toml
└── README.md
```

## Agent Quality Platform: proposed next phase

The platform would be a separate service, not a second SDK. The SDK remains the integration point within each agent application, while the platform centralizes data and quality operations across deployments.

| Platform component | Proposed responsibility |
| --- | --- |
| Telemetry and quality ingestion | Receive traces and standardized quality events; correlate by run and trace identifiers |
| Central evaluation service | Run shared evaluation policies, offline datasets, CI/CD gates, and scheduled or sampled online evaluations |
| Data storage | Retain quality results, trace references, and evaluation metadata |
| Quality analytics | Compare agents, versions, environments, and time periods |
| Monitoring and dashboards | Visualize correctness, relevance, latency, errors, and other supported metrics |
| Alerting | Detect regressions and notify application owners using configurable rules |
| Feedback loop | Review confirmed production failures and convert them into curated offline regression cases |
| Governance | Define access controls, redaction, retention, and evaluation policy ownership |

### Centralized quality workflow (target design)

```mermaid
flowchart TD
    A[Multiple instrumented agent applications] --> B[Trace and quality ingestion]
    B --> C[Correlate execution and evaluation records]
    C --> D[Apply evaluation policies]
    D --> E[Persist shared quality results]
    E --> F[Aggregate metrics by agent and version]
    F --> G[Dashboards and quality trends]
    F --> H{Quality threshold breached?}
    H -->|Yes| I[Notify responsible team]
    H -->|No| J[Continue monitoring]
    I --> K[Investigate trace and improve agent]
    K --> R[Curate confirmed failure as regression case]
    R --> T[Offline golden dataset and CI/CD tests]
    T --> A
```

The target design supports both application-side evaluation and centrally orchestrated evaluation. Central execution, storage, analytics, dashboards, and alert delivery are future work. Phoenix can remain the trace backend rather than rebuilding all observability features from scratch.

## Engineering principles

- **Separation of concerns:** agent logic, instrumentation, evaluation, export, and central analytics evolve independently.
- **Interoperability:** use OpenTelemetry and OTLP for trace transport rather than coupling agent code to one vendor.
- **Extensibility:** register evaluators through a common interface and introduce new metrics incrementally.
- **Traceability:** associate quality results with the execution that generated them.
- **Reliability:** preserve the application response if an evaluation callback raises an ordinary exception; future work will isolate individual evaluator failures and move expensive evaluation off the request path.
- **Privacy by design:** future production deployments should enforce payload redaction, access control, retention limits, and secure transport. Do not export sensitive prompts or credentials without an approved policy.

## Roadmap

1. **Prototype foundation:** contracts, decorators, trace hierarchy, optional OTLP export, correctness evaluator, and evaluation engine (implemented in the current prototype).
2. **SDK hardening:** automated positive and negative tests, async tool/retrieval coverage, evaluator failure isolation, timeout handling, and packaging.
3. **Expanded quality evaluation:** semantic correctness, relevance, groundedness, trajectory and tool-use evaluation, and evaluator versioning.
4. **Central platform foundation:** quality result ingestion, persistent storage, run/trace correlation, and background evaluation orchestration.
5. **Quality analytics and operations:** dashboards, comparisons across versions, regression monitoring, alerting, and governance.
6. **Continuous quality lifecycle:** golden datasets, CI/CD quality gates, online sampling, AWS CloudWatch operational monitoring, and a feedback loop that converts verified production failures into offline regression tests.

## Current validation and limitations

The local demo has produced a correctness score of `1.0`, preserved the agent's original response, and demonstrated the expected parent-child trace hierarchy. Local Phoenix trace visualization was verified during the initial integration. The latest engine demo was verified through terminal output; the supplied excerpt does not independently confirm the latest agent run ID or Phoenix ingestion. Negative-case evaluation, multi-evaluator behavior, and broader automated coverage remain to be validated.

The SDK is an early development prototype, not a production-ready platform. Evaluation currently runs synchronously in the agent callback, and registered evaluators run sequentially. Evaluation scores are printed locally; centralized persistence, dashboards, and alerts are not yet implemented.
