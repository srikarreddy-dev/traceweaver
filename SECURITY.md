# Security Policy

## Supported versions

Security fixes are applied to the latest version on the main branch. Older releases may not receive backports. Upgrade to the latest release before reporting an issue as still present.

## Reporting a vulnerability

Please do not report suspected vulnerabilities in public GitHub issues, discussions or pull requests.

Use GitHub's private vulnerability reporting / Security Advisories for this repository if that feature is enabled. If private reporting is unavailable, open a minimal public issue asking for a private contact route; do not include exploit details, payloads, secrets or personal data in that issue.

Include the affected version or commit, impact, prerequisites and a minimal reproduction that uses synthetic data. Allow maintainers reasonable time to investigate and prepare a fix before public disclosure. No response-time or remediation SLA is promised.

## Data handling

Trace files and SQLite databases can contain sensitive operation names, identifiers and attributes. Never attach real customer traces, credentials, prompt bodies or personal data to an issue. The OTLP receiver's attribute allowlist is a reduction measure, not a complete privacy boundary.
