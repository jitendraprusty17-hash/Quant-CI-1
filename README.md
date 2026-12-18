
<div align="center">

# QuantCI 

### Evidence-Driven CI Intelligence for Safer, More Efficient Software Delivery

[![Python](https://img.shields.io/badge/Python-3.14.10-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-Frontend-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Containerization-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Qiskit](https://img.shields.io/badge/Qiskit-Quantum_Research-6929C4?style=for-the-badge&logo=qiskit&logoColor=white)](https://www.ibm.com/quantum/qiskit)

[![QuantCI Workflow](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/quantci.yml/badge.svg?branch=main)](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/quantci.yml)
[![GitHub Stars](https://img.shields.io/github/stars/karthikkb0580-cmd/Quant-CI)](https://github.com/karthikkb0580-cmd/Quant-CI/stargazers)
[![GitHub Issues](https://img.shields.io/github/issues/karthikkb0580-cmd/Quant-CI)](https://github.com/karthikkb0580-cmd/Quant-CI/issues)
[![Last Commit](https://img.shields.io/github/last-commit/karthikkb0580-cmd/Quant-CI)](https://github.com/karthikkb0580-cmd/Quant-CI/commits/main/)

---

**Analyze Intelligently. Optimize Responsibly. Release Confidently.**

[Live Application](https://quant-ci-tawny.vercel.app) ·
[Repository Workspace](https://quant-ci-tawny.vercel.app/app/repositories) ·
[API Health](https://quantci-api.onrender.com/api/v1/health) ·
[GitHub Actions](https://github.com/karthikkb0580-cmd/Quant-CI/actions) ·
[Documentation](docs/) ·
[Report an Issue](https://github.com/karthikkb0580-cmd/Quant-CI/issues)

</div>

---

> **Development Status**
>
> QuantCI is an actively developed engineering and research prototype.
>
> Start with the [engineering runbook](docs/ENGINEERING_HARNESS.md) and [repository map](#repository-structure). Dated reports describe their original checkpoints.
>
> The current commit-intelligence safety gate requires full-suite execution when core impact is detected or remains unknown. Evidence-backed automatic test skipping is under development. Production deployment revision parity and net computational savings have not yet been established.

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Project Vision](#project-vision)
- [Current Capabilities](#current-capabilities)
- [System Architecture](#system-architecture)
- [Adaptive Commit Intelligence](#adaptive-commit-intelligence)
- [Core Functionality Discovery](#core-functionality-discovery)
- [Incremental Intelligence and Caching](#incremental-intelligence-and-caching)
- [Transitive Dependency Impact Analysis](#transitive-dependency-impact-analysis)
- [Code Intelligence Engine](#code-intelligence-engine)
- [Test Intelligence](#test-intelligence)
- [Optimization Engine](#optimization-engine)
- [Safety and Decision Engine](#safety-and-decision-engine)
- [Execution Modes](#execution-modes)
- [End-to-End Workflow](#end-to-end-workflow)
- [Quantum Computing Research](#quantum-computing-research)
- [Benchmarks and Evaluation](#benchmarks-and-evaluation)
- [Database Architecture](#database-architecture)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Installation](#installation)
- [GitHub Actions Integration](#github-actions-integration)
- [API Reference](#api-reference)
- [Testing and Validation](#testing-and-validation)
- [Security and Privacy](#security-and-privacy)
- [Deployment](#deployment)
- [Use Cases](#use-cases)
- [Limitations](#limitations)
- [Development Roadmap](#development-roadmap)
- [Documentation](#documentation)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Author](#author)

---

## Overview

QuantCI is an evidence-driven Continuous Integration intelligence platform designed to investigate how automated software validation can become more computationally efficient without compromising the visibility of software failures.

Modern software engineering teams rely on CI/CD pipelines to continuously validate code changes.

As applications grow, test suites become increasingly expensive to execute. Running every test for every commit can consume substantial computational resources, increase development feedback time, and introduce unnecessary infrastructure overhead.

QuantCI combines:

- Semantic commit analysis
- Abstract Syntax Tree analysis
- Core functionality discovery
- Incremental source intelligence
- Dependency graph construction
- Transitive dependency impact analysis
- Static security analysis
- Repository-specific historical test intelligence
- Statistical failure-risk estimation
- Budget-constrained test selection
- Conservative execution safety policies
- Shadow evaluation
- Experimental quantum optimization

Rather than treating every commit as equally risky, QuantCI investigates the relationship between code changes, application functionality, dependency impact, historical failures and available execution evidence.

The long-term objective is to determine the appropriate validation effort for each commit.

**The engineering principle is simple: optimize the cost of validation, not the visibility of failures.**

---

## Problem Statement

Traditional CI pipelines frequently execute predefined validation workflows regardless of the semantic importance of individual changes.

A documentation modification, authentication update, database migration and shared utility modification may trigger similar execution workloads despite having significantly different potential consequences.

This introduces several challenges:

| Challenge | Consequence |
|---|---|
| Repeated full-suite execution | Increased computational requirements |
| Growing test suites | Longer feedback cycles |
| Filename-based change detection | Incomplete understanding of behavioral impact |
| Hidden dependency relationships | Unexpected regressions |
| Inadequate historical intelligence | Poor test prioritization |
| Aggressive test skipping | Potentially missed failures |
| Repeated source analysis | Additional analysis overhead |
| Lack of uncertainty modeling | Unjustified execution decisions |

Simply reducing the number of executed tests is not sufficient.

An intelligent validation platform must also explain:

- Why a change is considered risky.
- Which components may be affected.
- Which tests are mandatory.
- Whether the available evidence is complete.
- Whether reduced execution is justified.
- Whether the analysis itself costs more than the validation work it saves.

QuantCI addresses these problems through conservative, evidence-based engineering.

---

## Project Vision

QuantCI aims to evolve into an adaptive computational optimization layer for CI/CD pipelines.

```mermaid
flowchart TD
    A[Software Repository] --> B[Commit Intelligence]
    B --> C[Semantic Change Understanding]
    C --> D[Core Functionality Discovery]
    D --> E[Dependency Impact Analysis]
    E --> F[Risk and Uncertainty Assessment]
    F --> G[Adaptive Validation Policy]
    G --> H[Minimum Necessary Validation]
    G --> I[Selective Validation]
    G --> J[Full Validation]
    H --> K[Measured Execution Evidence]
    I --> K
    J --> K
    K --> L[Continuous Evaluation]
    L --> F
```

The adaptive execution branches represent the intended architecture. The latest checkout intelligence implementation remains conservative and does not currently establish safe non-impact.

### Long-Term Objectives

- Reduce unnecessary CI computation.
- Understand commits beyond filenames and line counts.
- Identify application-critical functionality.
- Detect direct and indirect dependency impact.
- Reuse immutable analysis evidence.
- Prioritize relevant tests.
- Preserve mandatory validation.
- Quantify uncertainty.
- Measure actual runner-time savings.
- Improve developer feedback cycles.
- Provide transparent and auditable execution decisions.

---

## Current Capabilities

| Capability | Implementation Status |
|---|---|
| Repository management | Implemented |
| Repository-specific historical intelligence | Implemented |
| JUnit report ingestion | Implemented |
| Python static source analysis | Implemented |
| Semantic commit comparison | Implemented |
| Structured change classification | Implemented |
| Core functionality discovery | Implemented |
| Incremental core inventory caching | Implemented |
| Commit-specific dependency graphs | Implemented |
| Incremental dependency evidence caching | Implemented |
| Direct core impact analysis | Implemented |
| Transitive core impact analysis | Implemented |
| CI checkout safety veto | Implemented |
| Statistical test-risk estimation | Implemented |
| Classical budget-constrained optimization | Implemented |
| Shadow evaluation | Implemented |
| Mandatory test protection | Implemented |
| Evidence-backed low-risk clearance | In development |
| Automatic source-to-test mapping | Planned |
| Adaptive validation policy | In development |
| Representative net compute evaluation | Planned |
| Quantum optimization experiments | Research |
| Multi-language intelligence | Planned |

---

## System Architecture

```mermaid
flowchart TB

    USER[Developer / CI Operator]

    subgraph Presentation
        UI[React Frontend]
        DASH[Repository Workspace]
        REVIEW[Source Review]
        ANALYTICS[History and Shadow Analytics]

        UI --> DASH
        UI --> REVIEW
        UI --> ANALYTICS
    end

    subgraph Backend
        API[FastAPI Application]
        AUTH[Authentication and Authorization]
        HISTORY[Historical Intelligence]
        RISK[Statistical Risk Estimator]
        OPT[Classical Optimization Engine]
        READY[Readiness and Safety Policies]

        API --> AUTH
        API --> HISTORY
        HISTORY --> RISK
        RISK --> OPT
        OPT --> READY
    end

    subgraph CI[Trusted CI Environment]
        GIT[Immutable Git Snapshots]
        SEM[Semantic Commit Analyzer]
        CORE[Core Inventory]
        GRAPH[Dependency Graph Builder]
        CACHE[Incremental Evidence Cache]
        IMPACT[Transitive Impact Analyzer]
        SCAN[Static Security Scanner]
        DISCOVERY[Pytest Collection]
        GATE[Checkout Safety Gate]
        EXEC[Pytest Execution]
        REPORT[Sanitized JUnit Report]
        FINDINGS[Code Findings JSON]

        GIT --> SEM
        GIT --> CORE
        GIT --> GRAPH
        CACHE --> CORE
        CACHE --> GRAPH
        SEM --> IMPACT
        CORE --> IMPACT
        GRAPH --> IMPACT
        IMPACT --> GATE
        SCAN --> GATE
        DISCOVERY --> GATE
        GATE --> EXEC
        GATE --> FINDINGS
        EXEC --> REPORT
    end

    subgraph Persistence
        DB[(PostgreSQL)]
    end

    subgraph Research
        DATA[Historical Research Data]
        CLASSICAL[Classical Baselines]
        QUANTUM[QAOA Experiments]
        EVAL[Experimental Evaluation]

        DATA --> CLASSICAL
        DATA --> QUANTUM
        CLASSICAL --> EVAL
        QUANTUM --> EVAL
    end

    USER --> UI
    USER --> CI
    UI --> API
    API --> DB
    DISCOVERY --> API
    READY --> GATE
    REPORT --> API
```

### Architecture Responsibilities

| Component | Responsibility |
|---|---|
| React frontend | Application interface and analytics |
| FastAPI | API orchestration and application logic |
| PostgreSQL | Persistent repository and execution evidence |
| Semantic analyzer | Structured code-change understanding |
| Core inventory | Heuristic discovery of critical components |
| Dependency graph | Source-level dependency relationships |
| Evidence cache | Reuse unchanged source-analysis results |
| Impact analyzer | Direct and transitive dependency tracing |
| Static scanner | Heuristic security and criticality findings |
| Historical intelligence | Repository-specific temporal observations |
| Optimization engine | Budget-aware test recommendations |
| Safety gate | Conservative execution enforcement |
| CI client | Test discovery, execution and ingestion |
| Quantum research engine | Experimental optimization comparisons |

Repository tests execute inside the configured CI environment rather than on the QuantCI API server.

---

## Adaptive Commit Intelligence

QuantCI analyzes immutable Git snapshots to understand changes between a base commit and a head commit.

The objective is to go beyond filename-only and line-count-based heuristics.

```mermaid
flowchart LR
    A[Base Commit] --> C[Git Diff Acquisition]
    B[Head Commit] --> C
    C --> D[Source Blob Extraction]
    D --> E[AST Parsing]
    E --> F[Semantic Comparison]
    F --> G[Change Classification]
    G --> H[Structured Evidence]
```

### Analysis Pipeline

1. Resolve and validate commit identifiers.
2. Acquire changed-file information.
3. Retrieve source blobs from immutable Git objects.
4. Parse supported Python source.
5. Compare structural source representations.
6. Identify meaningful changes.
7. Classify changes using available evidence.
8. Record unresolved or unsupported cases.
9. Forward evidence to the core-impact analyzer.

### Change Understanding

The broader intelligence architecture investigates changes involving:

- Function definitions
- Class definitions
- Imports
- Expressions
- Control flow
- Executable statements
- Function signatures
- Source paths
- Added and deleted files
- Renamed files
- Non-functional modifications

Unsupported or incomplete analysis must not be interpreted as proof that a change is safe.

### Relevant Modules

| Module | Responsibility |
|---|---|
| `commit_diff.py` | Commit validation and Git change acquisition |
| `semantic_diff.py` | Structural source comparison |
| `commit_semantics.py` | Commit-specific semantic evidence |
| `change_classifier.py` | Structured change classification |

---

## Core Functionality Discovery

Core functionality discovery identifies source components that may be important to application behavior.

Examples of potentially critical components include:

- Authentication
- Authorization
- Database operations
- Transaction management
- Application services
- Security-sensitive logic
- API endpoints
- Optimization algorithms
- Shared infrastructure

These are heuristic candidates rather than a complete or authoritative specification of business importance.

```mermaid
flowchart TD
    A[Committed Source] --> B[Python AST Analysis]
    B --> C[Structural Evidence]
    C --> D[Core Candidate Discovery]
    D --> E[Core Inventory]
    E --> F[Dependency Impact Analysis]
```

The core inventory is associated with a specific Git commit so that historical and current analysis can be compared consistently.

The primary implementation is located in:

```text
backend/app/intelligence/core_discovery.py
```

---

## Incremental Intelligence and Caching

Trusted checkout analysis can reuse authenticated dynamic dependency findings across immutable snapshots. The cache reports hits, misses, rejected records and write status separately from impact evidence. Dynamic uncertainty still requires full validation. See the [engineering harness](docs/ENGINEERING_HARNESS.md#trusted-checkout-cache).

Repeatedly analyzing every source file can introduce significant computational overhead.

QuantCI implements bounded, repository-scoped evidence caches to reuse analysis results when immutable source identities remain unchanged.

```mermaid
flowchart TD
    A[Source File and Git Blob] --> B[Evidence Cache Lookup]
    B --> C{Matching Evidence Available?}
    C -->|Yes| D[Reuse Existing Evidence]
    C -->|No| E[Read and Parse Source]
    E --> F[Extract Evidence]
    F --> G[Update Bounded Cache]
    D --> H[Construct Current Snapshot]
    G --> H
```

### Core Inventory Cache

The core inventory cache reuses immutable blob-based source evidence between related commit analyses.

### Dependency Graph Cache

The dependency evidence cache stores import-analysis results.

Its cache identity includes:

- Analyzer version
- Relative source path
- Git blob identity
- File mode
- Module name
- Package context

This reduces unnecessary repeated source parsing while preserving the context needed for correct import interpretation.

### Current Graph Analysis Limits

| Parameter | Value |
|---|---:|
| Default cache capacity | 2,048 entries |
| Minimum permitted capacity | 1 entry |
| Maximum permitted capacity | 4,096 entries |
| Maximum Python graph files | 1,000 |
| Maximum graph source bytes | 16,000,000 |
| CI core-impact subprocess timeout | 90 seconds |

Cached entries continue to consume the source-byte analysis budget.

Import evidence is reused, but the final dependency graph is reconstructed for each commit snapshot.

This distinction is important when handling file additions, deletions, renames and changes to package layout.

The current caches are process-local. Persistent cross-run distributed caching is not yet established.

---

## Transitive Dependency Impact Analysis

A small modification can indirectly affect critical application functionality through multiple dependency relationships.

For example:

```mermaid
flowchart LR
    A[Changed Utility] --> B[Shared Service]
    B --> C[Application Service]
    C --> D[Critical Core Component]
```

Even when the core component itself is unchanged, a modified dependency may affect its behavior.

QuantCI constructs dependency graphs for both the base and head commits and performs reverse dependency traversal from changed source paths.

### Analysis Architecture

```mermaid
flowchart TB
    BASE[Base Commit] --> BG[Base Dependency Graph]
    BASE --> BI[Base Core Inventory]

    HEAD[Head Commit] --> HG[Head Dependency Graph]
    HEAD --> HI[Head Core Inventory]

    BASE --> DIFF[Semantic Commit Classification]
    HEAD --> DIFF

    BG --> IMPACT[Transitive Impact Analyzer]
    BI --> IMPACT
    HG --> IMPACT
    HI --> IMPACT
    DIFF --> IMPACT

    IMPACT --> DIRECT[Direct Core Evidence]
    IMPACT --> INDIRECT[Indirect Core Evidence]
    IMPACT --> UNKNOWN[Unresolved Evidence]

    DIRECT --> DECISION[Conservative Safety Decision]
    INDIRECT --> DECISION
    UNKNOWN --> DECISION
```

### Why Analyze Both Snapshots?

Analyzing only the newest version may overlook dependencies that were removed or renamed.

Base and head analysis helps preserve evidence associated with:

- Deleted dependencies
- Renamed source files
- Changed package structures
- Newly introduced relationships
- Previously existing dependency chains

### Current Impact States

| State | Meaning | Current Execution Policy |
|---|---|---|
| `candidate_detected` | Direct or indirect core candidate evidence exists | Full suite |
| `unknown` | Core safety has not been established | Full suite |

The current analyzer deliberately does not classify missing evidence as safe non-impact.

### Example Impact Report

The following is an illustrative response structure, not a measured execution result.

```json
{
  "base_sha": "<base-commit-sha>",
  "head_sha": "<head-commit-sha>",
  "analyzer_version": "quantci-transitive-impact-v1",
  "state": "candidate_detected",
  "direct_core_count": 1,
  "indirect_core_count": 2,
  "reasons": [
    "direct_core_candidate_match",
    "transitive_core_candidate_match"
  ],
  "evidence": [
    {
      "snapshot": "head",
      "changed_path": "app/utils.py",
      "core_path": "app/service.py",
      "chain": [
        "app/utils.py",
        "app/service.py"
      ]
    }
  ]
}
```

### Relevant Modules

```text
backend/app/intelligence/module_graph.py
backend/app/intelligence/commit_dependency_graph.py
backend/app/intelligence/transitive_impact.py
integrations/quantci_ci/core_impact.py
```

---

## Code Intelligence Engine

QuantCI includes a Python-focused static analysis engine for identifying potential security and code-quality concerns.

The scanner extracts evidence without importing the analyzed source into the static analysis process.

```mermaid
flowchart LR
    A[Repository Source] --> B[File Discovery]
    B --> C[Bounded Source Acquisition]
    C --> D[AST Parsing]
    D --> E[Static Analysis Rules]
    E --> F[Severity Classification]
    F --> G[Structured Findings]
    G --> H[CI Safety Gate]
```

### Analysis Objectives

- Detect potentially dangerous code patterns.
- Identify security-sensitive source components.
- Produce structured findings.
- Report incomplete analysis.
- Provide explainable evidence.
- Support conservative CI execution decisions.

### Severity Categories

| Severity | Interpretation |
|---|---|
| Critical | Potentially severe issue requiring immediate investigation |
| High | Significant risk requiring review |
| Medium | Potential issue requiring contextual evaluation |
| Low | Lower-priority finding |

Static findings are heuristic and may contain false positives or false negatives.

QuantCI does not claim to replace dedicated security scanners or professional security review.

### Run the Scanner

```powershell
python -m integrations.quantci_ci.code_scan
```

### Generated Findings

```text
.quantci/code_findings.json
```

The report may contain scanner coverage, findings, severity counts, core-impact evidence and full-suite execution requirements.

---

## Test Intelligence

QuantCI maintains repository-specific test observations to support statistically informed recommendations.

### Historical Intelligence Pipeline

```mermaid
flowchart LR
    A[CI Execution] --> B[JUnit Report]
    B --> C[Sanitization]
    C --> D[Authenticated Ingestion]
    D --> E[PostgreSQL]
    E --> F[Temporal Test Statistics]
    F --> G[Failure-Risk Estimation]
    G --> H[Test Recommendation]
```

### Collected Evidence

- Repository identity
- Commit identity
- CI run identity
- Execution attempt
- Test identifiers
- Test outcomes
- Execution durations
- Report ingestion time
- Recommendation identity
- Execution mode

Historical research datasets remain separate from live repository evidence.

Research data is not automatically treated as evidence for newly registered repositories.

### Statistical Failure-Risk Estimation

The default failure-risk estimator uses Beta-Bernoulli smoothing.

For test \(i\):

$$
p_i = \frac{f_i + 1}{n_i + 2}
$$

Where:

- \(p_i\) is the estimated failure probability.
- \(f_i\) is the number of eligible failures.
- \(n_i\) is the number of eligible pass/fail observations.

This avoids assigning absolute zero risk to a test that has never failed.

New tests receive a limited-history prior rather than a claim of calibrated failure probability.

### Duration Estimation

Execution duration is estimated from eligible positive timing observations.

The current approach uses the larger of the observed mean and median.

$$
t_i = \max(\operatorname{mean}(T_i), \operatorname{median}(T_i))
$$

Unknown timing remains unknown and receives conservative handling.

### Temporal Integrity

Historical recommendations must only use observations that were available before the recommendation cutoff.

QuantCI considers:

- Execution event time
- Server availability time
- Repository identity
- Candidate test identity

Future outcomes must not influence earlier recommendations.

---

## Optimization Engine

The production optimization engine uses a classical mandatory-aware selection strategy.

Given a collection of candidate tests, the objective is to maximize estimated failure-risk coverage within a sequential execution-time budget.

### Mathematical Formulation

$$
\max \sum_{i=1}^{N} p_i x_i
$$

Subject to:

$$
\sum_{i=1}^{N} t_i x_i \leq B
$$

$$
x_i \in \{0,1\}
$$

For every mandatory test:

$$
x_i = 1,\quad i \in M
$$

Where:

| Symbol | Meaning |
|---|---|
| \(p_i\) | Estimated failure-risk score |
| \(t_i\) | Estimated test duration |
| \(x_i\) | Binary test selection decision |
| \(B\) | Available execution budget |
| \(M\) | Mandatory test set |

### Greedy Risk-per-Second Strategy

Optional tests are prioritized using:

$$
r_i = \frac{p_i}{t_i}
$$

```mermaid
flowchart TD
    A[Candidate Tests] --> B[Historical Risk Estimates]
    B --> C[Duration Estimates]
    C --> D[Identify Mandatory Tests]
    D --> E[Reserve Mandatory Budget]
    E --> F[Rank Optional Tests]
    F --> G[Risk-per-Second Selection]
    G --> H[Recommendation]
    H --> I[Independent Safety Policies]
```

The greedy approach is computationally practical but does not guarantee a globally optimal solution.

If mandatory tests exceed the budget, QuantCI preserves the mandatory set and reports the budget as infeasible.

A recommendation is not equivalent to authorization to skip tests.

---

## Safety and Decision Engine

QuantCI follows a conservative execution philosophy.

When evidence is incomplete, uncertain or potentially risky, the system must favor full validation.

```mermaid
flowchart TD
    A[Commit and Candidate Test Evidence] --> B{Evidence Complete?}
    B -->|No| FULL[Full Configured Test Suite]
    B -->|Yes| C{Core Impact Detected?}
    C -->|Yes| FULL
    C -->|Unknown| FULL
    C -->|Future Proven Non-Impact| D{Readiness Requirements Satisfied?}
    D -->|No| FULL
    D -->|Yes| E{Mandatory Tests Protected?}
    E -->|No| FULL
    E -->|Yes| F{Selective Execution Authorized?}
    F -->|No| SHADOW[Full or Shadow Execution]
    F -->|Yes| SELECTIVE[Future Evidence-Backed Selective Execution]
    FULL --> REPORT[Record Actual Results]
    SHADOW --> REPORT
    SELECTIVE --> REPORT
```

The proven non-impact branch represents future functionality and is not reachable through the current core-impact classifier.

### Full-Suite Fallback Conditions

- Missing commit baseline
- Invalid checkout identity
- Incomplete semantic analysis
- Detected core candidate impact
- Unknown core impact
- Analysis timeout
- Unsuccessful test collection
- Missing mandatory tests
- Unknown test durations
- Insufficient repository history
- Failed readiness requirements
- Periodic full-validation requirement
- Relevant scanner safety findings
- Recommendation or network failures

### Default Readiness Requirements

| Requirement | Default |
|---|---:|
| Complete full-suite runs | 5 |
| Eligible observations | 20 |
| Duration coverage | Complete |
| Evaluable shadow runs | 5 |
| Observed failures | At least 1 |
| Aggregate failure recall | At least 0.95 |
| Periodic full-run interval | 10 recommendations |
| Maximum period without full testing | 7 days |

These are documented operator thresholds, not mathematical guarantees of safety.

A dataset containing no observed failures cannot establish failure-detection recall.

---

## Execution Modes

### Full Mode

Executes the entire configured test suite.

Used when:

- Risk is detected.
- Evidence is incomplete.
- Historical readiness is insufficient.
- Selective execution is disabled.
- Full validation is required by policy.

### Shadow Mode

Produces a recommendation while still executing the complete test suite.

This allows QuantCI to compare a proposed subset with actual full-suite outcomes.

```mermaid
flowchart LR
    A[Candidate Tests] --> B[Recommended Subset]
    A --> C[Full Test Execution]
    B --> D[Shadow Comparison]
    C --> D
    D --> E[Failure Recall]
    D --> F[Missed Failures]
    D --> G[Estimated Runtime Reduction]
```

Shadow evaluation helps determine whether a selection strategy deserves further investigation without hiding failures.

### Selective Mode

An explicitly enabled execution mode subject to independent backend and client safety policies.

The latest checkout safety veto prevents selective execution when core impact is detected or remains unknown.

Automatic evidence-backed selective execution remains a development objective.

---

## End-to-End Workflow

```mermaid
sequenceDiagram
    actor Developer
    participant Git as GitHub
    participant CI as GitHub Actions
    participant Intel as Commit Intelligence
    participant API as QuantCI API
    participant DB as PostgreSQL
    participant Test as Pytest

    Developer->>Git: Push commit
    Git->>CI: Trigger workflow
    CI->>Intel: Analyze base and head commits
    Intel->>Intel: Classify semantic changes
    Intel->>Intel: Discover core functionality
    Intel->>Intel: Build dependency graphs
    Intel->>Intel: Assess transitive impact
    Intel-->>CI: Impact evidence and safety status
    CI->>Test: Collect candidate tests
    Test-->>CI: Candidate test identities
    CI->>API: Request recommendation when authorized
    API->>DB: Retrieve eligible historical evidence
    DB-->>API: Historical observations
    API->>API: Apply optimization and readiness policies
    API-->>CI: Test recommendation
    CI->>CI: Apply independent checkout safety veto
    CI->>Test: Execute full or authorized test configuration
    Test-->>CI: Actual test outcomes
    CI->>API: Ingest sanitized JUnit report when authorized
    API->>DB: Store execution evidence
    API-->>CI: Ingestion response
```

The authenticated API operations apply to appropriately configured trusted CI executions.

Pull requests without credentials still execute their configured tests.

---

## Quantum Computing Research

QuantCI includes a separate research direction investigating quantum optimization for binary test-selection problems.

The production application remains classical.

### Research Objective

Compare classical and quantum-inspired or quantum optimization approaches using controlled test-selection instances.

### Research Architecture

```mermaid
flowchart TD
    A[Historical Candidate Tests] --> B[Binary Optimization Problem]
    B --> C[Classical Baseline]
    B --> D[QUBO Formulation]
    D --> E[Ising Representation]
    E --> F[QAOA Simulation]
    C --> G[Comparative Evaluation]
    F --> G
    G --> H[Solution Quality]
    G --> I[Runtime Overhead]
    G --> J[Budget Feasibility]
    G --> K[Approximation Performance]
```

### QUBO Formulation

A simplified penalized formulation is:

$$
H(x,s) =
-\sum_i p_i x_i
+
\lambda \left(\sum_i t_i x_i+s-B\right)^2
$$

Where:

- \(x_i\) represents binary test-selection variables.
- \(s\) is non-negative slack, encoded using binary variables.
- \(\lambda\) represents the constraint penalty.
- \(B\) is the execution budget.

Mandatory-test constraints must also be enforced through appropriate variable fixing or penalties.

### Quantum Approximate Optimization Algorithm

QAOA is investigated as an experimental approach for solving combinatorial optimization problems.

The research compares:

- Objective quality
- Constraint feasibility
- Solver runtime
- Approximation ratios
- Scaling behavior
- Computational overhead

QuantCI does not currently claim quantum advantage or production quantum-hardware acceleration.

---

## Benchmarks and Evaluation

### Historical Core Discovery Benchmark

The following results are recorded historical local development measurements.

They are not newly measured results for the latest commit.

| Benchmark | Recorded Result |
|---|---:|
| Python files analyzed | 195 |
| Core candidates discovered | 117 |
| Cold core discovery | 31.8079 seconds |
| Warm core discovery | 0.1209 seconds |
| Incremental core discovery | 0.1241 seconds |
| Warm cache hits | 195 |
| Incremental cache hits | 190 |
| Warm-cache speedup | Approximately 263.09× |

```mermaid
xychart-beta
    title "Historical Core Discovery Runtime"
    x-axis ["Cold", "Warm", "Incremental"]
    y-axis "Seconds" 0 --> 35
    bar [31.8079, 0.1209, 0.1241]
```

These measurements describe the core inventory discovery subsystem, not complete CI execution.

### Historical Test Validation

| Validation | Recorded Result |
|---|---|
| Backend regression | 467 passed |
| Backend regression skipped | 127 |
| Core inventory/cache tests | 24 passed |
| Earlier focused adaptive tests | 87 passed |

These results relate to earlier development checkpoints.

The latest dependency graph caching, transitive analysis and CI client integration require their own fresh validation.

### Complete Analysis Benchmark

| Measurement | Result |
|---|---:|
| Previous complete analysis | 131.425 seconds |
| Current CI analysis timeout | 90 seconds |
| Latest complete analysis | Pending measurement |

The performance objective is to reduce total analysis overhead while maintaining equivalent correctness.

### Proposed Performance Targets

| Target | Objective |
|---|---|
| Required | Complete within configured timeout |
| Engineering target | Under 30 seconds |
| Long-term optimization target | Under 5 seconds |

These are development targets, not achieved results.

### Evaluation Methodology

QuantCI evaluates computational optimization using both correctness and performance evidence.

Important metrics include:

- Analysis runtime
- Test execution runtime
- Total runner wall time
- Cold-cache performance
- Warm-cache performance
- Cache hit rate
- Cache invalidation correctness
- Failure recall
- Missed failures
- Mandatory-test coverage
- Full-suite fallback rate
- Recommendation feasibility

### Failure Recall

$$
\operatorname{Recall}
=
\frac{\text{Detected Failures}}
{\text{Total Observed Failures}}
$$

Recall is undefined when no failures are observed.

### Test Selection Rate

$$
\operatorname{SelectionRate}
=
\frac{\text{Selected Tests}}
{\text{Candidate Tests}}
$$

### Net Computational Savings

$$
T_{\text{saved}}
=
T_{\text{baseline}}
-
T_{\text{adaptive}}
$$

The adaptive runtime must include relevant overhead:

$$
T_{\text{adaptive}}
=
T_{\text{scan}}
+
T_{\text{analysis}}
+
T_{\text{collection}}
+
T_{\text{optimization}}
+
T_{\text{execution}}
+
T_{\text{reporting}}
$$

For overlapping operations, actual runner wall-clock measurements should be used instead of double-counting concurrent durations.

A reduction in the number of tests alone does not establish actual computational or financial savings.

---

## Database Architecture

PostgreSQL provides persistent storage for repository-scoped intelligence.

```mermaid
erDiagram

    LIVE_OWNERS ||--o{ LIVE_REPOSITORIES : owns
    LIVE_OWNERS ||--o{ LIVE_CREDENTIALS : manages
    LIVE_REPOSITORIES ||--o{ LIVE_CREDENTIALS : authorizes
    LIVE_REPOSITORIES ||--o{ LIVE_RUNS : records
    LIVE_REPOSITORIES ||--o{ LIVE_TEST_CASES : contains
    LIVE_REPOSITORIES ||--o{ LIVE_OPTIMIZATIONS : generates
    LIVE_RUNS ||--o{ LIVE_EXECUTIONS : contains
    LIVE_RUNS ||--o{ LIVE_RECEIPTS : receives
    LIVE_TEST_CASES ||--o{ LIVE_EXECUTIONS : observes
    LIVE_OPTIMIZATIONS ||--o{ LIVE_SELECTIONS : selects
    LIVE_TEST_CASES ||--o{ LIVE_SELECTIONS : references
    LIVE_OPTIMIZATIONS o|--o{ LIVE_RUNS : evaluates
```

This is a conceptual relationship diagram. Exact columns and constraints are defined by the repository's database models and Alembic migrations.

### Database Responsibilities

| Table | Responsibility |
|---|---|
| `live_owners` | Workspace ownership |
| `live_repositories` | Repository configuration |
| `live_credentials` | Scoped credential records |
| `live_runs` | CI execution metadata |
| `live_test_cases` | Repository-specific test identities |
| `live_receipts` | Report-ingestion identity |
| `live_executions` | Test execution observations |
| `live_optimizations` | Recommendation snapshots |
| `live_selections` | Selected test identities |

### Data Integrity

- Repository-specific ownership
- Foreign-key constraints
- Transactional report ingestion
- Idempotency protection
- Credential revocation
- Temporal evidence preservation
- Separation of live and research datasets

Database migrations are managed using Alembic.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite |
| Frontend build | Node.js, npm |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM and migrations | SQLAlchemy, Alembic |
| Static intelligence | Python AST, Git |
| Dependency intelligence | Commit-specific import graphs |
| Statistical intelligence | Historical probability estimation |
| Optimization | Classical greedy selection |
| Quantum research | Qiskit, QAOA |
| Testing | pytest, frontend unit and browser testing |
| CI/CD | GitHub Actions |
| Containerization | Docker |
| Frontend deployment | Vercel |
| Backend deployment | Render |

---

## Repository Structure

| Task | Start here |
|---|---|
| Start the local workspace | [Engineering harness](docs/ENGINEERING_HARNESS.md), [Windows launcher](Start-QuantCI.ps1) |
| Change a screen or API request | [React pages](frontend/src/pages), [hooks](frontend/src/hooks), [transport](frontend/src/lib) |
| Trace a request | [FastAPI application](backend/app/main.py), [routes](backend/app/api), [schema migrations](backend/migrations) |
| Check optimizer arithmetic | [Manual API](backend/app/api/optimization.py), [greedy selector](backend/app/history/optimizer.py), [independent replay](scripts/validation/verify_results.py) |
| Investigate a CI recommendation | [Repository selection](backend/app/continuous/selection.py), [shadow evaluation](backend/app/continuous/analytics.py), [readiness](backend/app/continuous/statistics.py) |
| Explain a full-suite decision | [CI client](integrations/quantci_ci/client.py), [checkout worker](integrations/quantci_ci/core_impact.py), [impact analysis](backend/app/intelligence) |
| Run regression checks | [Backend](backend/tests), [frontend](frontend/src), [browser](frontend/e2e), [research](tests), [validation scripts](scripts/validation) |
| Verify a release | [Deployment runbook](docs/DEPLOYMENT.md), [workflows](.github/workflows) |
| Reproduce offline experiments | [Research guide](research/README.md), [experiment code](src), [published results](results) |

Keep local credentials and runtime state in ignored paths. Preserve `.quantci/`, `.validation/`, `data/` and `docker-data/` when cleaning build artifacts. Git history retains earlier implementations.

---

## Installation

### Prerequisites

- Git
- Python 3.14.10
- Node.js 22
- npm
- PostgreSQL
- Docker Desktop if using the containerized database

The following commands use Windows PowerShell.

### 1. Clone the Repository

```powershell
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git

cd Quant-CI
```

### 2. Create a Virtual Environment

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned

.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

For the application runtime:

```powershell
python -m pip install --upgrade pip

python -m pip install -r requirements-runtime.txt
```

For full development and research:

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

```powershell
Copy-Item .env.example .env
```

Only create a new `.env` if one does not already exist.

Configure the PostgreSQL connection and required application settings using the provided environment example.

```env
DATABASE_URL=your_postgresql_connection_url
```

Never commit actual database credentials.

### 5. Start PostgreSQL

When using the supplied Docker configuration:

```powershell
docker compose up -d --wait postgres
```

Alternatively, configure an existing PostgreSQL instance using the documented connection settings.

### 6. Apply Database Migrations

```powershell
python -m alembic upgrade head
```

### 7. Build the Frontend

```powershell
Push-Location frontend

npm ci

npm run build

Pop-Location
```

### 8. Provision Workspace Ownership

```powershell
python -m backend.app.continuous.provision --name "My Workspace"
```

Store the generated owner credential securely.

Do not publish it in GitHub issues, screenshots or source files.

### 9. Start the Backend

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### 10. Access the Application

```text
http://127.0.0.1:8000
```

Repository workspace:

```text
http://127.0.0.1:8000/app/repositories
```

Local API documentation:

```text
http://127.0.0.1:8000/docs
```

### Frontend Development Mode

```powershell
cd frontend

npm ci

npm run dev
```

Configure development API connectivity according to the frontend environment examples.

### Windows Local Launcher

For an existing configured Windows development installation:

```powershell
powershell -NoProfile -File .\Start-QuantCI.ps1
```

The launcher requires existing local database and development dependencies.

Refer to the engineering harness documentation before using it on a new machine.

---

## GitHub Actions Integration

QuantCI provides a GitHub Actions workflow and reusable CI client.

### Integration Files

```text
integrations/github-actions/quantci.yml
integrations/quantci_ci/
```

### Required Repository Secrets

Navigate to:

```text
GitHub Repository
    Settings
        Secrets and variables
            Actions
                New repository secret
```

Configure:

| Secret | Description |
|---|---|
| `QUANTCI_API_URL` | Reachable QuantCI API HTTPS origin |
| `QUANTCI_REPOSITORY_ID` | Registered internal repository UUID |
| `QUANTCI_API_TOKEN` | Repository-scoped integration credential |

Example API origin:

```text
https://quantci-api.onrender.com
```

### Standard CI Execution

```powershell
python -m integrations.quantci_ci.client --require-ingestion -- tests backend/tests -q
```

### Commit-Aware Local Execution

```powershell
$head = (git rev-parse HEAD).Trim()

$base = (git rev-parse HEAD^).Trim()

python -m integrations.quantci_ci.client --base-commit $base --commit $head -- tests backend/tests -q
```

### Standalone Core Impact Analysis

```powershell
$head = (git rev-parse HEAD).Trim()

$base = (git rev-parse HEAD^).Trim()

python -m integrations.quantci_ci.core_impact $base $head
```

### Benchmark Complete Core Impact Analysis

```powershell
$head = (git rev-parse HEAD).Trim()

$base = (git rev-parse HEAD^).Trim()

$timer = [System.Diagnostics.Stopwatch]::StartNew()

python -m integrations.quantci_ci.core_impact $base $head

$exitCode = $LASTEXITCODE

$timer.Stop()

Write-Host "Analysis duration: $($timer.Elapsed.TotalSeconds) seconds"

Write-Host "Exit code: $exitCode"
```

### CI Artifacts

```text
.quantci/
├── code_findings.json
└── report.xml
```

### Workflow Behavior

- Acquires complete Git history.
- Discovers current candidate tests.
- Performs supported source intelligence.
- Evaluates checkout impact.
- Requests recommendations when authorized.
- Applies independent execution safety policies.
- Executes the configured test suite.
- Preserves test failure exit status.
- Generates sanitized reports.
- Uploads workflow artifacts.
- Ingests reports on configured trusted executions.

The workflow supplies the base SHA for supported push and pull-request events.

Manual workflow dispatch has no implicit commit baseline.

### External Repository Integration

Copy the integration package and workflow template into the authorized target repository.

Adjust:

- Python version
- Project dependencies
- Test paths
- Workflow branches
- Repository configuration

The client requires pytest and `defusedxml==0.7.1` alongside relevant project dependencies.

Commit-aware intelligence additionally requires matching `backend.app.intelligence` modules on the Python path.

A standalone client without these modules can still execute and ingest tests, but must not claim successful core-impact analysis.

### Pull Request Security

The supplied workflow does not expose integration credentials to untrusted pull-request executions.

Only configured trusted default-branch executions receive the integration secrets.

The workflow uses restricted repository permissions and does not automatically install itself into external repositories.

---

## API Reference

### Health and Readiness

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Application liveness and revision |
| GET | `/api/v1/readiness` | Database and migration readiness |

### Repository Management

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/repositories` | List owned repositories |
| POST | `/api/v1/repositories` | Register repository |
| GET | `/api/v1/repositories/{id}` | Retrieve repository |
| PATCH | `/api/v1/repositories/{id}` | Configure repository |

### Integration Management

| Method | Endpoint |
|---|---|
| GET | `/api/v1/repositories/{id}/integrations` |
| POST | `/api/v1/repositories/{id}/integrations` |
| DELETE | `/api/v1/repositories/{id}/integrations/{credential}` |
| GET | `/api/v1/repositories/{id}/workflow` |

### Historical Intelligence

| Method | Endpoint |
|---|---|
| POST | `/api/v1/repositories/{id}/reports` |
| GET | `/api/v1/repositories/{id}/tests` |
| GET | `/api/v1/repositories/{id}/statistics` |
| GET | `/api/v1/repositories/{id}/runs` |
| GET | `/api/v1/repositories/{id}/readiness` |

### Optimization and Analytics

| Method | Endpoint |
|---|---|
| PATCH | `/api/v1/repositories/{id}/tests/critical` |
| POST | `/api/v1/repositories/{id}/optimize` |
| GET | `/api/v1/repositories/{id}/optimizations` |
| GET | `/api/v1/repositories/{id}/analytics` |

Repository APIs require appropriate ownership and bearer credentials.

Interactive OpenAPI documentation is available in the documented development configuration and disabled in production.

---

## Testing and Validation

### Dependency Intelligence Tests

```powershell
python -m pytest backend/tests/test_dependency_graph_cache.py -v
```

### Transitive Impact Tests

```powershell
python -m pytest backend/tests/test_transitive_impact.py -v
```

### CI Client Tests

```powershell
python -m pytest backend/tests/test_ci_client.py -v
```

### End-to-End CI Tests

```powershell
python -m pytest backend/tests/test_ci_end_to_end.py -v
```

### Combined Adaptive Intelligence Validation

```powershell
python -m pytest backend/tests/test_dependency_graph_cache.py backend/tests/test_transitive_impact.py backend/tests/test_ci_client.py backend/tests/test_ci_end_to_end.py -v
```

### Static Scanner Tests

```powershell
python -m pytest tests/test_code_scan.py -v
```

### Backend Regression

```powershell
python -m scripts.validate_local --scope backend
```

### PostgreSQL Integration Validation

Configure a suitable database test environment.

```powershell
python -m scripts.validate_local --scope backend --postgres
```

### Frontend Validation

```powershell
cd frontend

npm ci

npm run lint

npm test

npm run format:check

npm run build
```

### Engineering Harness

```powershell
python -m scripts.validate_local --scope frontend
```

### Linting

```powershell
python -m ruff check backend src tests scripts/validation integrations
```

### Formatting Verification

```powershell
python -m ruff format --check backend src tests scripts/validation integrations
```

### Formatting

```powershell
python -m ruff format backend src tests scripts/validation integrations
```

Skipped database tests must not be reported as successfully executed database integration tests.

---

## Security and Privacy

QuantCI implements defense-oriented controls across repository management, source intelligence and CI integration.

### Authentication and Authorization

- Workspace ownership
- Repository-scoped credentials
- Expiring credentials
- Credential revocation
- Hashed bearer-secret storage
- Cross-repository access protection

### Source Analysis Security

- Bounded source acquisition
- Immutable commit analysis
- Path validation
- Supported source-type restrictions
- Conservative handling of unresolved source
- Analysis timeouts
- Static analysis without importing analyzed source

### Report Ingestion Security

- Authenticated report submission
- XML parsing restrictions
- Rejection of dangerous XML constructs
- Request-body limits
- Transactional ingestion
- Duplicate-report protection
- Sanitized report artifacts

### CI Security

- Restricted workflow permissions
- No integration credentials for untrusted pull requests
- Explicit execution authorization
- Independent checkout validation
- Mandatory-test preservation
- Failure-preserving exit codes

### Privacy Considerations

Test names and identifiers can contain sensitive parameter values.

Users should avoid placing credentials or personal information inside test identifiers.

QuantCI does not claim comprehensive vulnerability detection or enterprise security certification.

---

## Deployment

### Deployment Architecture

```mermaid
flowchart LR
    USER[Developer] --> VERCEL[Vercel Frontend]
    VERCEL --> RENDER[Render FastAPI Backend]
    RENDER --> PG[(PostgreSQL)]

    GITHUB[GitHub Repository] --> ACTIONS[GitHub Actions]
    ACTIONS --> RENDER
    ACTIONS --> ARTIFACTS[CI Artifacts]
```

### Configured Deployment Targets

| Service | URL |
|---|---|
| Frontend | [QuantCI Application](https://quant-ci-tawny.vercel.app) |
| Repository workspace | [Repository Dashboard](https://quant-ci-tawny.vercel.app/app/repositories) |
| Backend | [QuantCI API](https://quantci-api.onrender.com) |
| API health | [Health Endpoint](https://quantci-api.onrender.com/api/v1/health) |
| API readiness | [Readiness Endpoint](https://quantci-api.onrender.com/api/v1/readiness) |

These are configured deployment destinations. Their availability and revision parity should be verified independently.

### Backend Configuration

Configure required environment variables through the hosting provider's secure configuration interface.

```env
DATABASE_URL=your_production_database_connection
```

Production startup coordinates database migrations before serving application traffic.

### Verify Hosted Frontend

```powershell
Invoke-RestMethod "https://quant-ci-tawny.vercel.app/build.json"
```

### Verify Backend

```powershell
Invoke-RestMethod "https://quantci-api.onrender.com/api/v1/health"

Invoke-RestMethod "https://quantci-api.onrender.com/api/v1/readiness"
```

### Production Smoke Test

```powershell
$revision = (git rev-parse HEAD).Trim()

python -m scripts.validation.smoke_deployment --frontend-url https://quant-ci-tawny.vercel.app --api-url https://quantci-api.onrender.com --expected-revision $revision
```

The frontend and backend must expose the intended deployed revision.

Historical engineering documentation identifies a hosted revision mismatch that requires independent verification.

Do not modify revision reporting merely to make deployment checks pass.

---

## Use Cases

### CI/CD Infrastructure Optimization

Investigate reducing unnecessary validation workloads while retaining conservative safety policies.

### Software Engineering Teams

Provide structured evidence about commit changes and potential dependency impact.

### DevOps Engineering

Evaluate repository-specific execution history, readiness and CI recommendations.

### DevSecOps

Combine static code findings with conservative validation decisions.

### Large Python Repositories

Explore incremental source intelligence and dependency-based impact analysis.

### Cloud Infrastructure Research

Measure whether adaptive validation produces actual runner-time and computational savings.

### Academic Research

Investigate statistical test selection, classical optimization and experimental quantum optimization.

---

## Limitations

QuantCI is an engineering and research prototype with explicit limitations.

### Source Intelligence

- Current semantic intelligence is primarily Python-focused.
- Static imports cannot fully resolve dynamic imports.
- Reflection and runtime dependency injection may introduce hidden relationships.
- External services are not fully represented by source import graphs.
- Core discovery uses heuristic evidence.
- A complete static graph does not establish complete behavioral understanding.

### Execution Intelligence

- Automatic source-to-test mapping is not yet complete.
- Safe non-impact classification has not yet been implemented.
- Current core-impact states require full execution.
- Historical failure probability is not a guarantee of future behavior.
- Selective runs cannot reveal failures in omitted tests.
- Shadow evaluation is limited to eligible matched observations.

### Performance

- Large repositories may exceed analysis limits.
- Complete analysis may exceed configured timeouts.
- Current caches are process-local.
- Persistent distributed caching is a future engineering objective.
- Net computational savings remain to be established across representative repositories.

### Deployment

- Hosted frontend and backend revision parity requires verification.
- Live GitHub OAuth and authenticated artifact backfill require additional end-to-end validation.
- Repository registration does not independently prove GitHub repository ownership.

### Quantum Research

- No production quantum advantage has been demonstrated.
- Quantum experiments remain separate from operational CI execution.
- Classical optimization remains the production approach.

---

## Development Roadmap

### Phase 1 — Historical and Statistical Intelligence

- [x] Repository-specific test history
- [x] JUnit report ingestion
- [x] Temporal evidence handling
- [x] Statistical failure-risk estimation
- [x] Duration estimation

### Phase 2 — Classical Optimization

- [x] Budget-constrained selection
- [x] Mandatory test protection
- [x] Risk-per-second ranking
- [x] Recommendation persistence
- [x] Shadow evaluation

### Phase 3 — Continuous Integration

- [x] GitHub Actions integration
- [x] CI client implementation
- [x] Repository credentials
- [x] Test collection
- [x] Sanitized report ingestion
- [x] Readiness policies

### Phase 4 — Semantic Commit Intelligence

- [x] Immutable Git snapshot analysis
- [x] Structured semantic comparison
- [x] Change classification
- [x] Core functionality discovery
- [x] Incremental core inventory evidence

### Phase 5 — Dependency Impact Intelligence

- [x] Commit-specific dependency graphs
- [x] Incremental import evidence caching
- [x] Reverse dependency traversal
- [x] Base and head snapshot analysis
- [x] Direct core impact evidence
- [x] Transitive core impact evidence
- [x] CI checkout safety veto

### Phase 6 — Performance and Correctness Validation

- [ ] Benchmark latest complete impact analysis
- [ ] Measure cold and warm performance
- [ ] Establish cached and uncached result parity
- [ ] Profile Git source acquisition overhead
- [ ] Investigate analysis timeout conditions
- [ ] Measure memory consumption
- [ ] Evaluate representative external repositories

### Phase 7 — Evidence-Driven Adaptive Execution

- [ ] Explicit evidence completeness contract
- [ ] Conservative non-impact classification
- [ ] Documentation-only validation policy
- [ ] Non-functional source-change validation
- [ ] Runtime dependency uncertainty handling
- [ ] Automatic source-to-test mapping
- [ ] Dependency-aware mandatory test selection
- [ ] Explainable execution decisions

### Phase 8 — Computational Savings Evaluation

- [ ] Full-suite baseline measurements
- [ ] Shadow-based policy comparison
- [ ] Actual runner-time evaluation
- [ ] Missed-failure analysis
- [ ] Analysis-overhead accounting
- [ ] Repository-scale performance comparison
- [ ] Limited opt-in adaptive execution

### Phase 9 — Advanced Intelligence

- [ ] Multi-language semantic analysis
- [ ] Improved business-criticality inference
- [ ] Persistent evidence caching
- [ ] Cross-run incremental intelligence
- [ ] Advanced uncertainty modeling
- [ ] Improved flaky-test modeling
- [ ] Larger-scale optimization evaluation

### Phase 10 — Platform Expansion

- [ ] Portable CI integrations
- [ ] Broader Git provider support
- [ ] Organization-level analytics
- [ ] Enterprise policy configuration
- [ ] Independent reproducible benchmarks
- [ ] Continued quantum optimization research

---

## Documentation

| Document | Purpose |
|---|---|
| [Engineering Harness](docs/ENGINEERING_HARNESS.md) | Development and validation workflows |
| [Continuous Intelligence Delivery](docs/CONTINUOUS_INTELLIGENCE_DELIVERY.md) | CI intelligence and integration |
| [Deployment Guide](docs/DEPLOYMENT.md) | Production deployment |
| [Jury Walkthrough](docs/JURY_DEMO.md) | Demonstration walkthrough |
| [Engineering Rules](AGENTS.md) | Repository engineering guidelines |
| [GitHub Actions](https://github.com/karthikkb0580-cmd/Quant-CI/actions) | Actual workflow execution results |
| [Commit History](https://github.com/karthikkb0580-cmd/Quant-CI/commits/main/) | Development progress |

---

## Troubleshooting

### Python Dependency Errors

```powershell
python --version

python -m pip install -r requirements.txt

python -m pip check
```

### PostgreSQL Connection Errors

```powershell
docker compose ps

docker compose up -d --wait postgres

python -m alembic upgrade head
```

Verify `DATABASE_URL` and database availability.

### Git Commit Analysis Errors

```powershell
git status --short

git fetch origin

git log -5 --oneline

git rev-parse HEAD
```

Ensure that the requested head commit matches the checked-out commit.

Both base and head commit objects must be locally available.

### Scanner Report Unavailable

```powershell
python -m integrations.quantci_ci.code_scan
```

Check source acquisition limits and scanner output.

### Impact Analysis Timeout

```powershell
$head = (git rev-parse HEAD).Trim()

$base = (git rev-parse HEAD^).Trim()

Measure-Command {
    python -m integrations.quantci_ci.core_impact $base $head
}
```

Investigate analysis overhead instead of bypassing the safety policy.

### Selective Execution Not Enabled

Verify:

- Repository readiness
- Available historical evidence
- Mandatory test requirements
- Explicit execution authorization
- Current checkout safety status

The latest analyzer deliberately requires full execution for detected or unknown core impact.

### Frontend Deployment Errors

```powershell
cd frontend

npm ci

npm run lint

npm run build
```

Verify that the deployed frontend and backend expose the intended revision.

---

## Contributing

Contributions should prioritize correctness, reproducibility, security and transparent performance measurements.

### Contribution Workflow

```powershell
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git

cd Quant-CI

git checkout -b feature/your-feature
```

Implement the change and add relevant regression tests.

```powershell
python -m ruff check backend src tests scripts/validation integrations

python -m scripts.validate_local --scope backend
```

### Contribution Guidelines

- Preserve existing safety controls.
- Add reproducible regression tests.
- Avoid fabricated repository histories.
- Preserve actual failure outcomes.
- Document incomplete evidence.
- Distinguish measured results from proposed targets.
- Do not expose secrets.
- Maintain repository ownership isolation.
- Validate cache correctness.
- Preserve mandatory-test execution.
- Document meaningful architectural decisions.

Changes that authorize reduced validation should include explicit evidence and tests covering relevant failure scenarios.

---

## Author

<div align="center">

### Karthik K B

**Developer and AI/ML Engineering Student**

Interested in:

Artificial Intelligence · Software Engineering · Developer Infrastructure · CI/CD Optimization · Applied Machine Learning · Quantum Computing

[![GitHub](https://img.shields.io/badge/GitHub-karthikkb0580--cmd-181717?style=for-the-badge&logo=github)](https://github.com/karthikkb0580-cmd)

</div>

---

## Final Vision

QuantCI explores a future where CI/CD pipelines understand the potential consequences of software changes before deciding how much computational effort to allocate to validation.

The objective is not simply to execute fewer tests.

The objective is to execute the appropriate validation, preserve meaningful failure evidence, and make every optimization decision explainable.

<div align="center">

---

# QuantCI

**Intelligent Validation. Responsible Optimization. Trustworthy Engineering.**

If you find this project interesting, consider starring the repository.

[![Star QuantCI](https://img.shields.io/github/stars/karthikkb0580-cmd/Quant-CI?style=social)](https://github.com/karthikkb0580-cmd/Quant-CI)

</div>
