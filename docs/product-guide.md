# traceweaver — product guide and edition specification

**Status: public engineering preview.** Local AI trace and evaluation quality gates. Intended audience: AI developers comparing equivalent offline evaluation workloads. No paid edition is currently available. Community and merged preview features are implemented; the remaining edition rows are requirements, not shipped functionality.

## Get started

Python 3.11+; `python -m pip install -e .` from a trusted checkout.

### First workflow

Generate evaluation reports with `traceweaver-eval dataset.json outputs.json --label baseline --output baseline.json`; repeat with candidate outputs. Run `traceweaver-compare baseline.json candidate.json`. For explicitly measured USD totals, use `from traceweaver.budgets import cost_budget; print(cost_budget("0.10", "0.30", "0.20"))`. A pass indicates the candidate increase fits the supplied budget, not a verified provider invoice.

### Verification and troubleshooting

- Reproduce the repository's README test commands on your checked-out revision.
- Historical CI for the merged foundation: [workflow 48640270192](https://github.com/srikarreddy-dev/traceweaver/actions/runs/48640270192). This is evidence for that revision, not a warranty of future builds.
- Start with synthetic inputs, keep credentials out of source and issue reports, and retain the revision, configuration and sanitized error output when filing a bug.
- If analysis fails or output is incomplete, do not treat an absent finding as proof of safety.

Reference material: [Case study](case-study.md), README CLI references and `tests/test_budgets.py`.

## Edition boundaries and acceptance criteria

| Edition | Scope | Status and required evidence |
|---|---|---|
| Community | Existing documented core | Available from repository; follow current version and limitations |
| Pro | Integrated quality, latency and explicit cost gates; repeatable export workflow | First capability available as public preview; remaining work requires documented interface, positive/negative regression tests, clean-install verification and versioned export |
| Team | Shared evaluation datasets, versioned configurations and review history | Planned; demonstrate two authorized users, denied cross-scope access, configuration versioning and conflict behavior |
| Enterprise | Access-controlled collection, retention, redaction, external audit and operational security validation | Planned; threat model, least privilege, retention/recovery tests, independent review and support terms required |
| Commercial/OEM | Separately negotiated support, integration or future proprietary add-ons | Not offered; ownership, dependency review and written agreement required |

## Operational and security limits

Synthetic demo is not live monitoring; supplied costs and equivalent workloads are prerequisites. Use trusted local inputs and follow the repository's security boundaries. No service-level agreement, hosted operation, compliance certification or production readiness is promised.

## Licensing and distribution

The existing MIT license continues to apply to the public code and its existing grants. Do not move already-published features behind an exclusive proprietary grant or imply that a paid key is needed to exercise MIT rights. A future paid offer may sell support, managed services, or separately developed proprietary add-ons after ownership and dependency review. No new license, price, entitlement service, checkout or billing system is authorized by this guide. Keep license verification and legal terms separate from runtime configuration.

## Release checklist

- [ ] Complete remaining Pro scope and end-to-end acceptance tests.
- [ ] Complete Team and Enterprise controls; verify isolation and audit claims.
- [ ] Record ownership and third-party notices; obtain maintainer approval of any commercial terms.
- [ ] Publish versioned package, reproducible setup, migration/rollback notes and support/security contact process.
- [ ] Independently review release; do not market unfinished features as available.

## Integrated cost gate preview

Use `traceweaver-compare baseline.json candidate.json --baseline-cost-usd 0.10 --candidate-cost-usd 0.30 --max-cost-increase-usd 0.20`. All three explicit decimal strings are required together. The cost gate is combined with evaluation/latency gates, returning 1 on regression, 2 on invalid inputs and 0 on pass. Costs must describe equivalent workloads; no token prices are inferred. The public preview is not a paid entitlement.

## Reviewed regression profiles (local collaboration preview)

Example `profile.json`: `{"schema_version":1,"profile_id":"review","revision":3,"gates":{"max_regressions":0,"max_pass_rate_drop":0,"max_p95_increase_ms":null,"max_cost_increase_usd":"0.20"}}`. Use `traceweaver-compare baseline.json candidate.json --profile profile.json --baseline-cost-usd 0.10 --candidate-cost-usd 0.31`. The exit code is 1 if the increase exceeds 0.20 USD; pass/latency gates still apply. Set optional latency or cost limits to null to disable those gates; non-null latency/cost limits require their corresponding inputs. Profile thresholds cannot be overridden by CLI thresholds. Optionally pin exact file bytes with --expected-profile-sha256. Output includes profile ID, revision and digest. Profiles are local reviewed files, not hosted permissions or authenticated approvals.

## Comparison audit evidence preview

Add `--review-evidence` to `traceweaver-compare`. Reports include canonical JSON fingerprints of parsed baseline/candidate evaluation reports, normalized trace captures when supplied, and explicit cost arguments when supplied. The final evidence digest binds the comparison result, gates and any profile provenance. This does not copy raw trace attributes into the evidence section. Verify using `traceweaver.audit_evidence.verify_evidence(report, expected_sha256)` with an independently trusted digest. These are normalized-data fingerprints, not exact file hashes, authenticated signatures, invoice validation or immutable audit storage. Treat both source reports and digests as potentially sensitive; retain source revisions and artifacts separately.

## Release source inventory

Run `python3 tools/release_inventory.py > /tmp/source-inventory.json` from a clean repository root and `python3 tools/release_inventory.py --verify /tmp/source-inventory.json` against the same revision. CI tests the inventory tool and archives a bounded, deterministic manifest of tracked regular files, Git blob IDs and SHA-256 hashes of checkout bytes. Dirty tracked files and unsupported file types fail closed; untracked files are intentionally excluded. This requires a trusted checkout with no concurrent writer, and line-ending conversion can change hashes. It is a source inventory, not a dependency SBOM, signed provenance, reproducible binary build or security certification. Retain the manifest independently.

## Strict evaluation input validation

Evaluation JSON files now reject duplicate object keys. The JSON-equality grader treats duplicate-key model output as a failed case rather than accepting the last value. Comparison reports require an integer schema version and scores, valid labels, and summary counts/rate consistent with the case rows. Invalid inputs fail rather than producing a gate decision. This validates report consistency, not the truth of claimed evaluation results or the identity of their producer.
