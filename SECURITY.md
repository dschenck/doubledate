# Security policy

## Supported versions

Security fixes are made in the latest release of `doubledate`. Please check that the issue
is present in the latest release before reporting it.

## Reporting a vulnerability

Please **do not open a public issue** for a security vulnerability.

Report it privately with [GitHub's private vulnerability reporting](https://github.com/dschenck/doubledate/security/advisories/new)
(the "Report a vulnerability" button in the Security tab of the repository).

Please include:

- the version of `doubledate` and of Python,
- a minimal example which reproduces the problem,
- the impact as you understand it.

## What to expect

This is a small project maintained in spare time, so these are intentions rather than guarantees:

- an acknowledgement within 7 days,
- an assessment of the report (accepted or not, and why) within 14 days,
- for an accepted report, a fix released as soon as is reasonably possible, with an advisory crediting you if you wish.

The vulnerability is disclosed publicly once a fixed version has been released, or after 90 days, whichever comes first.

## Scope

`doubledate` is a date and calendar library: it performs no input/output or network
access. Vulnerabilities in its dependencies (`python-dateutil`, `sortedcontainers`)
should be reported to those projects.
