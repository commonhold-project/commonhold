# Security policy

## What to report

- **A vulnerability in code or tooling in this repository**, including its GitHub Actions workflows.
- **Guidance that leads to insecure implementations.** If following the architecture or a profile as written would expose a person's credentials, data or money, that is a security issue in this project.

Vulnerabilities in the specifications and products listed in the [landscape](docs/landscape.md) belong to their own maintainers. Report them there. If the finding changes how this project should describe or use that specification, open a normal issue here once it is public.

## How to report

Use GitHub's private reporting: [Report a vulnerability](https://github.com/commonhold-project/commonhold/security/advisories/new). The report is visible only to the maintainers.

Please do not open a public issue or discussion for an unfixed vulnerability. Weaknesses in the design that are already publicly known, such as the limits of prompt-injection defences, can be discussed in the open.

## What to expect

The project has a single maintainer and no service-level commitment. You can expect an acknowledgement within seven days and an honest assessment after that. Fixes are published together with an advisory that credits the reporter, unless they prefer to stay unnamed.

There are no versioned releases with separate support windows. Reports are assessed against the current `main` branch.
