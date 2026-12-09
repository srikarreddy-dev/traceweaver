# Regression comparison (v0.6)

Create baseline.json and candidate.json as described in [evaluation](evaluation.md), then:

    traceweaver-compare baseline.json candidate.json --output comparison.json

The default gate fails on any previously passing case that is now failed/missing, or a reduced overall pass rate. A regression still fails if an improvement elsewhere masks it in the aggregate. Set --max-regressions N or --max-pass-rate-drop 0.05 to deliberately relax gates (0.05 means five percentage points). Exit 0 means passed, 1 means gate failed, 2 means malformed input. Reports must have the same dataset fingerprint, case IDs and graders. Scores are validated and aggregates recalculated. A fingerprint identifies a grading contract, not proof of authenticity; compare only trusted reports.

Optional --baseline-traces and --candidate-traces compare observed counts, error rates, tool failure rates, p50 and p95 latency. --max-p95-increase-ms N adds an absolute latency gate. The trace samples are independent and not automatically matched to cases or model versions. Keep workloads equivalent and repeat measurements; these are descriptive regressions, not statistical significance tests. The engine does not execute prompts/models itself.
