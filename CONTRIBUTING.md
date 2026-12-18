# Contributing to HebVoice & HebNikud

Ideas, bug reports, pronunciation feedback, benchmarks on new GPUs, and pull requests are very welcome!

## Reporting pronunciation issues
If **HebNikud** mispronounces a Hebrew word or homograph:
1. Open a GitHub Issue with the exact unvocalized sentence.
2. Include what `/nikud` produced and what the correct pronunciation (or vocalized Hebrew) should be.
3. Every validated example helps improve the next open release.

## Pull requests
- Keep the codebase clean, self-contained, and 100% open-source (MIT / Apache-2.0 compatible).
- Never include private credentials, personal voice recordings without explicit open-source release, or proprietary datasets.
- Run `python3 -m py_compile server/*.py` and `bash -n deploy/*.sh` before submitting.
