# Contributing to AppCleaner

Thanks for taking an interest in AppCleaner!

## Before you start

- Check existing issues and pull requests to avoid duplicating work.
- For a major feature or a change to cleanup behavior, open an issue first to discuss the idea.
- Keep changes focused and explain why they are useful.
- Never include passwords, tokens, private files, or personal information in an issue or pull request.

## Reporting a bug

Please include:

1. AppCleaner version.
2. Windows version.
3. Relevant hardware information, especially GPU model for GPU-related issues.
4. Steps to reproduce the issue.
5. What you expected to happen.
6. What actually happened.
7. Any error message or log that does not contain private information.

Do not attach dumps or logs that may contain personal data without checking them first.

## Suggesting a feature

Describe the problem the feature would solve, how you imagine it working, and whether it changes which applications AppCleaner may close.

## Code contributions

1. Fork the repository.
2. Create a branch for your change.
3. Make the smallest clear change that solves the problem.
4. Test the affected behavior on Windows.
5. Update the README or changelog when user-visible behavior changes.
6. Open a pull request describing the change and how you tested it.

## Safety expectations

Changes that affect process selection, protected processes, normal closing, or force-closing need extra care.

- Do not weaken Windows process protections.
- Do not make force-closing the default.
- Do not silently expand the set of applications targeted by a cleanup mode.
- Explain any behavior that could cause unsaved work to be lost.
- Never add code that collects or sends user data without clear disclosure and a legitimate need.

## Style

- Prefer readable, straightforward Python.
- Keep dependencies to a minimum.
- Avoid unrelated formatting changes.
- Add comments where behavior would otherwise be difficult to understand.

By contributing, you agree that your contributions may be distributed under the project's MIT License.
