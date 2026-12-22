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

Create a CMake project, add a library with one command and build with the compiler you already have. No include or link paths to set up.

```bash
stoke init myapp      # new C++20 project
cd myapp
stoke add spdlog      # pick a version, fetched from GitHub
stoke build
stoke run
```

> **Early stage.** stoke builds CMake projects. Libraries come straight from their GitHub repositories. See the [documentation site](https://dvdsvds.github.io/stoke/).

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

You also need [CMake](https://cmake.org/download/) 3.20+ and a C/C++ compiler: gcc, clang or MSVC. Adding libraries also needs git.

### Verifying a download (optional)

Every release asset is built by GitHub Actions and has a [build provenance attestation](https://docs.github.com/en/actions/security-guides/using-artifact-attestations-to-establish-provenance-for-builds). Verify a downloaded file with the [GitHub CLI](https://cli.github.com):

```bash
gh attestation verify stoke-1.0.0-linux-x86_64.tar.gz --owner dvdsvds
```

### From source

Requires Python 3.11+.

```bash
git clone https://github.com/dvdsvds/stoke.git
cd stoke
pip install -e .
```

## Projects

`stoke init [name] [standard]` creates a project. The standard can be `20`, `c++23`, `c17`, and so on. With no arguments it asks for the location (the current directory by default) and the project name, and creates a folder with that name there. With options but no name, it initializes the current directory.

```
myapp/
  CMakeLists.txt
  include/
  src/
  tests/
```

It is an ordinary CMake project, so IDEs and plain `cmake` work too, as long as `stoke` is on `PATH` when the project uses packages.

## Libraries

```bash
stoke add fmt                     # pick from the list of tags
stoke add fmt@12.2.1              # a tag, branch or commit
stoke add owner/repo              # any GitHub repository
stoke add gabime/spdlog@v1.17.0 -D SPDLOG_FMT_EXTERNAL=ON   # pass a CMake option
stoke remove spdlog
```

```cmake
stoke_add_package(fmtlib/fmt 12.2.1)
stoke_add_package(gabime/spdlog v1.17.0 OPTIONS SPDLOG_FMT_EXTERNAL=ON)
```

- Short names come from [`packages/packages.toml`](packages/packages.toml). Any GitHub repository with a `CMakeLists.txt` can be added by `owner/repo`. A library is linked to every target declared after its line.
- If stoke can't tell which target to link, name it with `--target <name>`.
- **Dependencies:** `stoke_add_package()` lines in a library's `CMakeLists.txt` are downloaded with it. When a library needs another one through `find_package()`, `stoke add` adds it too: the repository comes from `packages.toml`, or stoke asks for it once.
- `stoke.lock` records the tag and commit, so a moved tag doesn't change your build.
- Downloaded code runs as part of your build. Add only repositories you trust.

## Commands

| Command | What it does |
| --- | --- |
| `stoke init` | Create a project |
| `stoke add` / `stoke remove` | Manage libraries |
| `stoke check` / `stoke update` | List and apply new library versions |
| `stoke build` / `stoke run` / `stoke test` | Configure and build with CMake, run, test with ctest |
| `stoke clean` | Delete the build directories |
| `stoke change packages project\|global` | Keep library sources in this project or share them in `~/.stoke` |
| `stoke watch` | Build and run again on every change |
| `stoke install cpp` | Install a project-local gcc (Windows downloads only for now) |
| `stoke self-update` | Update stoke |

Run `stoke --help` for the full list.

Build settings (standard, flags, targets) live in `CMakeLists.txt`. `--release` and `--profile <type>` select the CMake build type, and `CC`, `CXX` and `CMAKE_GENERATOR` are respected. On Windows stoke picks gcc if it is installed.

## License

MIT
