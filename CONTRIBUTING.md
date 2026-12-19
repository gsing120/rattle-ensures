# Contributing

Good first contributions:

- Scanner: recognise contracts stated in other common shapes
  (for example `Pre:` / `Post:` docstring lines, or `icontract` and
  `deal` decorators from other libraries).
- Scanner: report coverage per file and a worst-files summary.
- Runtime: an async-aware decorator path with tests.
- Examples: a parser boundary, a permission check, a pagination helper,
  each with contracts a reviewer would actually approve.

Rules:

- One change per PR, with a test. The test suite is stdlib `unittest`:
  `python -m unittest discover -s tests -v`
- Never claim proofs. Runtime contracts check executed inputs only,
  and the README says so. Keep that honesty in code and docs.
- A broken clause must fail loudly, never pass silently.
- No new runtime dependencies. Standard library only.
