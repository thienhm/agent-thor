# Agent Thor audit remediation

Fix the findings in the November 28 Skills.sh reports on a branch from upstream main. Land the credential fixes first and the external-content and installation changes in a separate commit.

The security skill reports source locations and rule names without returning matched lines or values. Its credential examples validate OAuth callback state, encode token request fields, and retain the current Keychain item if an update fails. Replace the incomplete runtime secret-fetching example with guidance on the required attestation exchange. Simulator examples use synthetic inputs. Users enter real credentials directly. Simulator app text remains task data, and destructive operations retain target-specific confirmation.

Figma briefs and PR text inform the requested work. The user's request governs external actions. Preserve the upstream authorization requirement for Code Connect writes. The Thor orchestrator reports missing specialists and directs users to the installation guide.

Verify the changed behavior with synthetic fixtures and run the existing tests. Check published audit results once Skills.sh reports on the revised files.
