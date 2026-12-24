# Contributing

1. Create a feature branch from `main`.
2. Keep every desktop action in a dedicated skill module.
3. Do not pass voice transcripts directly to a shell or command interpreter.
4. Validate URLs, paths, and all user-controlled values.
5. Add tests for each new skill, including rejected or malformed inputs.
6. Run `pytest` before opening a pull request.
7. Keep credentials, audio recordings, and local configuration out of Git.
