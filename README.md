<p align="center">
  <img src="docs/images/logo.png" alt="stoke" width="400">
</p>

<h2 align="center">C/C++ package manager and build tool.</h2>

<p align="center">
  <a href="https://github.com/dvdsvds/stoke/releases/latest"><img src="https://img.shields.io/github/v/release/dvdsvds/stoke" alt="Latest release"></a>
  <a href="https://github.com/dvdsvds/stoke/actions/workflows/release.yml"><img src="https://img.shields.io/github/actions/workflow/status/dvdsvds/stoke/release.yml?label=build" alt="Build status"></a>
  <a href="https://github.com/dvdsvds/stoke/blob/main/LICENSE"><img src="https://img.shields.io/github/license/dvdsvds/stoke" alt="License"></a>
</p>

<p align="center"><b>English</b> · <a href="docs/README_ko.md">한국어</a></p>

Add a library with one command and build with the compiler you already have. No build script to write, no include or link paths to set up.

```bash
stoke init myapp      # new C++20 project
cd myapp
stoke add spdlog      # downloads spdlog and the fmt version it needs
stoke build
stoke run
```

> **Early stage.** stoke has been C/C++ only since 4.0.0. The package manager (`stoke add`) is new in 4.1.0, and only `fmt` and `spdlog` are available so far. Releases up to 3.0.0 are the older multi-language tool. See the [documentation site](https://dvdsvds.github.io/stoke/).

## Installation

### Windows
Download the installer from [Releases](https://github.com/dvdsvds/stoke/releases/latest). Python is bundled, so there are no prerequisites.

### macOS / Linux
Download `stoke-X.Y.Z-macos-<arch>.tar.gz` or `stoke-X.Y.Z-linux-<arch>.tar.gz` from [Releases](https://github.com/dvdsvds/stoke/releases/latest), extract it to a fixed location, and add that to your `PATH` permanently. Python is bundled.

```bash
mkdir -p ~/.local/share
tar xzf stoke-*.tar.gz -C ~/.local/share
echo 'export PATH="$HOME/.local/share/stoke:$PATH"' >> ~/.bashrc   # zsh: ~/.zshrc
```

Open a new terminal (or `source ~/.bashrc`) and `stoke --version` should work. The binaries are not code-signed: on macOS, Gatekeeper blocks the first run. Right-click (or Ctrl-click) the `stoke` binary, choose "Open", and confirm once.

You also need a C/C++ compiler: gcc, clang or MSVC.

### Verifying a download (optional)

Every release asset is built by GitHub Actions and has a [build provenance attestation](https://docs.github.com/en/actions/security-guides/using-artifact-attestations-to-establish-provenance-for-builds). Verify a downloaded file with the [GitHub CLI](https://cli.github.com):

```bash
gh attestation verify stoke-4.0.1-linux-x86_64.tar.gz --owner dvdsvds
```

### From source

Requires Python 3.11+.

```bash
git clone https://github.com/dvdsvds/stoke.git
cd stoke
pip install -e .
```

## Projects

`stoke init [name] [standard]` creates a project. The standard can be `20`, `c++23`, `c17`, and so on. Without a name it initializes the current directory, and with no arguments at all it asks interactively.

## Libraries

```bash
stoke add fmt           # newest version that fits your other dependencies
stoke add fmt@11.2.0    # exact version
stoke add fmt@^11       # any compatible 11.x
stoke remove fmt
```

- `stoke add` writes to `[dependencies]` in `stoke.toml`: the exact version it picked, or the requirement you gave (`"^1.2"`, `">=1.2, <2"`, `"*"`).
- Dependencies of a library are added automatically. stoke picks one version of each package that satisfies every requirement, and explains the conflict if none exists.
- `stoke add` downloads the source and checks its SHA-256. The next build compiles it with your compiler and options. The result is reused across projects (under `~/.stoke`, or `STOKE_HOME`).
- `stoke.lock` records the versions and checksums, and later builds keep using them.

Recipes live in [`packages/`](packages/), one TOML file per library. To propose a new one, run `python scripts/recipes.py new <owner>/<repo>`, fill in the draft and open a pull request.

Not supported yet: C targets using packages, and `build_system = "cmake"` / `"meson"`.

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

[dependencies]
spdlog = "1.17.0"

[profiles.asan]
compile_flags = ["-O1", "-g"]
compiler = "clang"            # "gcc" (default), "clang" or "msvc"
```

## Commands

| Command | What it does |
| --- | --- |
| `stoke init` / `stoke new` | Create a project, or add one to a workspace |
| `stoke add` / `stoke remove` | Manage libraries |
| `stoke build` / `stoke run` / `stoke test` | Build, run, and test |
| `stoke watch` / `stoke hot-reload` | Rebuild or restart on file changes |
| `stoke install cpp` | Install a project-local gcc (Windows downloads only for now) |
| `stoke doctor` | Check the compiler and project setup |
| `stoke self-update` | Update stoke |

Run `stoke --help` for the full list.

## Features

- Parallel, incremental builds with header dependency tracking
- gcc, clang and MSVC (gcc is used unless a profile picks another)
- Debug, release and custom build profiles
- Existing CMake or Meson projects with `build_system = "cmake"` / `"meson"`
- Tests with a bundled [doctest](https://github.com/doctest/doctest) (C++), ctest or meson test
- Build cache, shareable through a directory (`STOKE_REMOTE_CACHE_DIR`) or HTTP (`STOKE_REMOTE_CACHE_URL`, see `stoke cache-server`)
- VSCode settings and `compile_commands.json` generation
- Workspaces and `pre_build` / `post_build` hooks

**Security note:** `pre_build` and `post_build` run through the shell exactly as written in `stoke.toml`. Check them before building a project you don't trust.

## License

MIT
