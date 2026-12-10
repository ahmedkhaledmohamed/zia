# Exposed database credential remediation

## Problem Framing
Making the repository public exposed a database password in historical documentation and migration helpers. The requested response was to investigate the exposure, invalidate accessible credentials, remove embedded values, and prevent recurrence.

## Approach
Inspect current source, preserved Git history, available hosting configuration, repository security alerts, and retained workflow output while withholding credential values. Prepare the source changes in an isolated branch and verify migration configuration handling without running migrations.

## Key Decisions
Require database configuration from the environment and suppress exception details that could disclose connection values. Add a pinned secret scanner with a database password rule and remove an expired embedded test token.

## Pivots
The historical database hostname no longer resolved and the connected hosting account contained no clusters, so its revocation could not be verified. The audit also identified an active historical monitoring token requiring separate revocation and a public mobile configuration key requiring a different assessment.

## Outcome
Prepared the credential removal and prevention changes for review, and enabled repository secret scanning and push protection. Monitoring-token revocation, the review checkpoint, and publishing remain separate pending actions; no history rewrite or production migration was performed.
