# Contributing to stoke

## Bug reports

Open an issue with:
- Your OS/architecture and `stoke --version`
- The exact command you ran and its full output
- Your `CMakeLists.txt` (redact anything sensitive)

## Feature requests

Open an issue describing the use case, not just the feature — what are you trying to do that stoke can't do today?

## Development setup

```bash
git clone https://github.com/dvdsvds/stoke.git
cd stoke
pip install -e .
stoke --help
```

No build step — it's a pure Python package, `pip install -e .` gives you a live `stoke` command backed by the checkout.

## Scope

stoke is a C/C++ package manager and build tool. Support for other languages is out of scope.

## Pull requests

- Keep PRs focused — one feature/fix per PR is easier to review than a bundle.
- If you're fixing a bug, a minimal repro (a `CMakeLists.txt` + steps) in the PR description helps a lot.
- Run the relevant `stoke` commands against a real scaffolded project before opening the PR — this repo doesn't have an automated test suite yet, so manual verification is the bar.

## Documentation

Non-obvious design decisions and bug investigations get written up under [`docs/report/`](./docs/report/), one file per change (`YYYY-MM-DD HH-MM [tag] title.md`). Not required for every PR, but if you're fixing something subtle, a short writeup there helps future contributors understand why.
