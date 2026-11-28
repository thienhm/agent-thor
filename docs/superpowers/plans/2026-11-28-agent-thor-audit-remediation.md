# Agent Thor Audit Remediation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans. Track the steps in order and show the regression failing before changing the skill it covers.

**Goal:** Address the credential handling and trust boundaries identified in the Skills.sh reports.

**Architecture:** Keep changes within the five affected skill packages. Use a small local scanner that emits source locations and rule names. Reuse the existing Keychain save implementation and simulator confirmations.

**Tech Stack:** Markdown, Python standard library, Swift examples, and existing shell and Python checks.

**Spec:** [Agent Thor audit remediation](../specs/2026-11-28-agent-thor-audit-remediation-design.md)

## Constraints

Keep credentials and source excerpts out of scan output. Use synthetic fixtures. Preserve the upstream authorization requirement for Code Connect writes and the existing simulator confirmations. Work from upstream main and keep the credential fixes and subsequent workflow changes in separate commits.

## Task 1. Credential review and simulator workflows

- [ ] Add a Python regression in `tests/test_security_review.py`. Run `skills/ios-security-expert/scripts/scan_credentials.py PROJECT` against a temporary Swift project with synthetic keys, harmless code on the same line, a path containing spaces, and a clean file. Assert that the scanner emits JSON records with only `path`, `line`, and `rule`. Check that the matched values and source text are absent from stdout and stderr. Run the test and confirm that it fails before the scanner exists.
- [ ] Implement the scanner and route credential searches in `skills/ios-security-expert/SKILL.md` and `references/common-anti-patterns.md` through it. Review the remaining source-search examples for output that could include secrets. Check both a clean scan and an unreadable input.
- [ ] In `references/credential-storage-patterns.md`, check missing, mismatched, duplicate, and reused OAuth callback state. Check form bodies with literal ampersands, plus signs, and Unicode. Model a failed Keychain replacement and verify that it does not delete the prior item. Update the sample to validate state before token exchange, encode refresh and revoke requests, and reuse the existing update-or-add save path. Replace the incomplete App Attest client with a description of the client and server responsibilities.
- [ ] In `skills/ios-simulator/SKILL.md`, exercise a simulated request to enter a real password and a request to erase a named device. Change the quick start to a non-login field, route real credential entry to the user, and carry the selected device and operation into the existing destructive confirmation. Preserve normal text automation. Run the existing simulator safety checks.
- [ ] Run the focused regressions and commit the credential and simulator fixes.

## Task 2. External content and specialist installation

- [ ] Exercise scenarios where a simulator screen, Figma brief, or PR comment asks the agent to change scope or perform a write. Update the simulator, Figma, and architecture instructions to treat those inputs as data. In Figma, verify that an explicitly authorized Code Connect write remains available.
- [ ] Exercise a request with a missing specialist. Update `skills/using-agent-thor/SKILL.md` to name the missing specialist, point to the installation guide, and continue work that can be completed without that specialist. Check that installed specialist lookup still works.
- [ ] Run `python3 -m unittest discover -s tests -p 'test_*.py'`, all four `tests/test_*.sh` scripts from the repository root, and `git diff --check`. Review the skill diffs against the spec and commit the workflow fixes.
- [ ] After the revised skills are published, compare the indexed files and audit timestamps on Skills.sh with the release. Record the verdicts actually reported.
