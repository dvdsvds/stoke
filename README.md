<p align="center">
  <img src="docs/images/logo.png" alt="stoke" width="400">
</p>

<h2 align="center">C/C++ package manager and build tool.</h2>

<p align="center">
  <a href="https://github.com/dvdsvds/stoke/releases/latest"><img src="https://img.shields.io/github/v/release/dvdsvds/stoke" alt="Latest release"></a>
  <a href="https://github.com/dvdsvds/stoke/actions/workflows/release.yml"><img src="https://img.shields.io/github/actions/workflow/status/dvdsvds/stoke/release.yml?label=build" alt="Build status"></a>
  <a href="https://github.com/dvdsvds/stoke/blob/main/LICENSE"><img src="https://img.shields.io/github/license/dvdsvds/stoke" alt="License"></a>
</p>

stoke lets C/C++ developers focus on code instead of project setup.

> **Work in progress.** stoke is C/C++ only since 4.0.0, and its own package manager is new: only a few libraries are available so far. Releases up to 3.0.0 are the older multi-language tool, and the [documentation site](https://dvdsvds.github.io/stoke/) still describes them.

## Installation

### Windows
Download the installer from [Releases](https://github.com/dvdsvds/stoke/releases/latest). Python is bundled — no prerequisites.

### macOS / Linux
Download `stoke-X.Y.Z-macos-<arch>.tar.gz` or `stoke-X.Y.Z-linux-<arch>.tar.gz` from [Releases](https://github.com/dvdsvds/stoke/releases/latest), extract it to a fixed location, and add that to your `PATH` permanently. Python is bundled — no prerequisites.
```bash
mkdir -p ~/.local/share
tar xzf stoke-*.tar.gz -C ~/.local/share
echo 'export PATH="$HOME/.local/share/stoke:$PATH"' >> ~/.bashrc   # zsh: ~/.zshrc
```
Open a new terminal (or `source ~/.bashrc`) and `stoke --version` should work. A bare `export PATH=...` only lasts for the current shell session.
Not code-signed: on macOS, Gatekeeper will block the first run. Right-click (or Ctrl-click) the `stoke` binary, choose "Open", and confirm once.

### Verifying a download (optional)

Every release asset (the Windows installer and the macOS/Linux tarballs) is built by GitHub Actions and has a [build provenance attestation](https://docs.github.com/en/actions/security-guides/using-artifact-attestations-to-establish-provenance-for-builds) proving it was built from this repo's source by this repo's release workflow, not tampered with in between. Verify a downloaded file with the [GitHub CLI](https://cli.github.com):
```bash
gh attestation verify stoke-4.0.0-linux-x86_64.tar.gz --owner dvdsvds
```

### From source

Requires Python 3.11+.

```bash
git clone https://github.com/dvdsvds/stoke.git
cd stoke
pip install -e .
```

## Quick start

```bash
stoke init myapp        # C++20 by default
cd myapp
stoke build
stoke run
```

`stoke init [name] [standard]` — the standard can be `20`, `c++23`, `c17`, and so on. Without a name it initializes the current directory; with no arguments at all it asks interactively.

## Libraries

```bash
stoke add fmt           # latest version
stoke add fmt@11.2.0    # exact version
stoke add fmt@^11       # any compatible 11.x
stoke remove fmt
```

`stoke add` writes the version to `[dependencies]` in `stoke.toml`: `"1.2.3"` (exact), `"^1.2"`, `">=1.2, <2"` or `"*"`. Without a version it picks the newest one that works with your other dependencies. The next build downloads the source, checks its SHA-256, compiles it with your compiler and options, and reuses the result across projects (under `~/.stoke`, or `STOKE_HOME`). `stoke.lock` records the version and checksum.

Recipes live in [`packages/`](packages/), one TOML file per library (currently `fmt` and `spdlog`). A recipe's dependencies are added automatically: stoke picks one version of each package that satisfies every requirement, preferring what `stoke.lock` records, and stops with an explanation if none exists. Not supported yet: C targets using packages, and `build_system = "cmake"` / `"meson"`.

## Configuration

```toml
[project]
name = "myapp"
version = "0.1.0"
lock_mode = "commit"          # stoke.lock at the project root

[targets.myapp]
language = "cpp"              # "c" or "cpp"
cpp_standard = "c++20"
sources = ["src/**/*.cpp"]    # "!pattern" excludes
include_dirs = ["include"]
test_sources = ["tests/*.cpp"]

[profiles.asan]
compile_flags = ["-O1", "-g"]
compiler = "clang"            # "gcc" (default), "clang" or "msvc"
```

## Features

- Parallel, incremental builds with header dependency tracking
- gcc, clang and MSVC (gcc is used unless a profile picks another)
- Debug/release and custom build profiles
- Project-local gcc: `stoke install cpp --version=15.2.0` (Windows downloads only for now)
- Delegation to existing CMake or Meson projects with `build_system = "cmake"` / `"meson"`
- `stoke test` with a bundled [doctest](https://github.com/doctest/doctest) (C++), ctest or meson test
- `stoke watch` and `stoke hot-reload`
- Build cache, shareable through a directory (`STOKE_REMOTE_CACHE_DIR`) or HTTP (`STOKE_REMOTE_CACHE_URL`, see `stoke cache-server`)
- Lock file recording the compiler used
- VSCode settings and `compile_commands.json` generation
- Workspaces: `stoke init --workspace`, `stoke new <name>`, `stoke build --all`
- `pre_build` / `post_build` hooks

Run `stoke --help` for the full command list.

**Security note:** `pre_build`/`post_build` run through the shell exactly as written in `stoke.toml`. Check them before building a project you don't trust.

## License

MIT
