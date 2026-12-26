<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.png">
    <img src="docs/images/logo.png" alt="stoke" width="400">
  </picture>
</p>

<h2 align="center">C/C++ package manager and build tool</h2>

<p align="center">
  <a href="https://github.com/dvdsvds/stoke/releases/latest"><img src="https://img.shields.io/github/v/release/dvdsvds/stoke" alt="Latest release"></a>
  <a href="https://github.com/dvdsvds/stoke/blob/main/LICENSE"><img src="https://img.shields.io/github/license/dvdsvds/stoke" alt="License"></a>
</p>

<p align="center"><b>English</b> · <a href="docs/README_ko.md">한국어</a></p>

stoke is a C/C++ package manager and build tool that creates CMake projects, adds libraries from GitHub repositories, and builds, runs and tests the result. It handles library source downloads, include paths and link settings automatically.

stoke is at an early stage (alpha).

## Features

- **Project creation:** `stoke init` creates a C or C++ CMake project. The default standard is C++20.
- **Libraries:** `stoke add` downloads a library from GitHub, builds it with your project and links it. The repository must contain a `CMakeLists.txt`.
- **Dependencies:** libraries that a library requests through `stoke_add_package()` or `find_package()` are added with it. If the repository is not in the [package list](packages/packages.toml), stoke asks for it.
- **Pinned versions:** `stoke.lock` records the tag and commit of each library.
- **Build, run, test:** `stoke build`, `stoke run` and `stoke test` call CMake and CTest. `stoke watch` builds and runs again when a source file is saved.
- **Run-time files:** files in `assets/` are copied next to the program in every build.
- **Project-local GCC (Windows only):** `stoke install cpp` downloads GCC into the project.

stoke does not provide prebuilt library binaries.

## Requirements

| Item | Requirement |
| --- | --- |
| Operating system | Windows x64, macOS arm64, Linux x86_64 (glibc 2.35 or later) for the release files |
| CMake | 3.20 or later |
| Compiler | GCC, Clang or MSVC with support for the standard your project uses |
| Git | Required to add libraries |
| Python | Not required for the release files. 3.11 or later to install from source |

stoke does not check for a minimum compiler version.

## Installation

### Windows

Run `stoke-setup-X.Y.Z.exe` from the [latest release](https://github.com/dvdsvds/stoke/releases/latest) and select **Add stoke to PATH environment variable**. The default location is `%LOCALAPPDATA%\Programs\stoke`.

### macOS and Linux

Download the `.tar.gz` file for your system from the [latest release](https://github.com/dvdsvds/stoke/releases/latest) and run the following commands in the download folder. stoke is installed in `~/.local/share/stoke`.

```bash
mkdir -p ~/.local/share
tar xzf stoke-*.tar.gz -C ~/.local/share
echo 'export PATH="$HOME/.local/share/stoke:$PATH"' >> ~/.bashrc   # zsh: ~/.zshrc
```

The release files are not code-signed. If macOS blocks the first run, Control-click the `stoke` file and choose **Open**.

### From source

```bash
git clone https://github.com/dvdsvds/stoke.git
cd stoke
pip install -e .
```

### Check the installation

Open a new terminal and run the following command.

```bash
stoke --version
```

## Usage

Create a project and add a library.

```bash
stoke init myapp
cd myapp
stoke add fmtlib/fmt@12.2.1
```

Replace `src/main.cpp` with the following code.

```cpp
#include <fmt/core.h>

int main() {
    fmt::print("Hello {}\n", 42);
}
```

Build and run it.

```bash
stoke build
stoke run
```

The program prints `Hello 42`. Build results are stored in `.stoke/build/`.

| Command | Action |
| --- | --- |
| `stoke init [name] [standard]` | Create a project |
| `stoke add <name>[@tag]`, `stoke remove <name>` | Add or remove a library |
| `stoke check`, `stoke update` | List or apply new library versions |
| `stoke build`, `stoke run`, `stoke test` | Build, run, test |
| `stoke watch` | Build and run again whenever a source file is saved. Changes in `assets/` are only copied |
| `stoke reload` | Update a project's stoke files after upgrading stoke |
| `stoke clean` | Delete the build results |
| `stoke change packages project\|global` | Choose where library sources are stored |
| `stoke install cpp`, `stoke uninstall cpp` | Manage the project-local GCC |
| `stoke self-update` | Update stoke |

`stoke build --release` creates a Release build. Compiler options and targets are set in `CMakeLists.txt`. Run `stoke <command> --help` for the options of a command.

### Files used at run time

Files that the program reads while it runs, such as settings, images and fonts, are stored in `assets/` in the project folder. Every build copies the folder next to the program, for example to `.stoke/build/debug/assets/style.css`.

- When the program is moved to another folder, `assets/` must be moved with it.
- Debug and Release builds each have their own copy, which uses additional disk space.
- Changes made directly to a copied file are overwritten by the next build.

Targets that are not built by `stoke_project()` use [`stoke_copy_assets(<target>)`](https://dvdsvds.github.io/stoke/configuration/cmakelists/#assets).

### Library code

Library code runs as part of your build. Add only repositories you trust.

## Documentation

- [Documentation site](https://dvdsvds.github.io/stoke/): commands, `CMakeLists.txt` functions, `stoke.lock`, compilers
- [User guide (Korean)](docs/HOW_TO_USE_KO.md)

## Project structure

| Path | Contents |
| --- | --- |
| `src/stoke/cli/` | Command definitions |
| `src/stoke/` | Project files, package download, CMake calls |
| `packages/packages.toml` | Short library names and their repositories |
| `docs/` | Korean README and user guide |
| `website/docs/` | Documentation site |
| `scripts/`, `.github/workflows/` | Release and deployment |

The public interface is the `stoke` command and the CMake functions `stoke_add_package()`, `stoke_project()` and `stoke_copy_assets()`. The Python modules are internal.

## Testing

`stoke test` runs the tests of a project created with stoke. Each file in `tests/` is one test program, and exit code 0 is a pass.

stoke itself has no automated test suite. The release workflow that raises the version runs `init`, `add`, `build` and `run` on Ubuntu first.

## Troubleshooting

| Symptom | Solution |
| --- | --- |
| `cmake not found in PATH` | Install CMake and open a new terminal. |
| `no CMakeLists.txt with project()` | Run the command in the project folder. |
| `cmake configure failed` | Check that a compiler is installed and in `PATH`. |
| `Version conflict` | Choose one tag with `stoke add owner/repo@<tag>`. |
| A changed compiler is not used | Run `stoke build --force`. |

Known limitations:

- On Windows with MinGW, stoke 1.2.3 and earlier cannot build a project whose path contains non-ASCII characters such as Korean.
- On Windows with MinGW, source file names in `src/` must be ASCII.
- File names in `tests/` must be ASCII on every operating system, because they become CMake target names.
- File names in `assets/` cannot contain a semicolon (`;`), a backslash or a line break.

Submit bug reports to [GitHub Issues](https://github.com/dvdsvds/stoke/issues) with the operating system, the output of `stoke --version`, the command and its full output, and `CMakeLists.txt`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, bug reports, feature requests and pull requests.

## Versions and compatibility

Changes in each version are listed in [Releases](https://github.com/dvdsvds/stoke/releases). There is no formal compatibility policy yet.

`stoke build` updates unmodified build rules created by an earlier `stoke init`. stoke does not read `stoke.toml` from older versions; run `stoke init` in the project folder to create `CMakeLists.txt`.

## License

stoke is released under the [MIT License](LICENSE). Libraries added with `stoke add` keep their own licenses.

stoke uses [watchdog](https://pypi.org/project/watchdog/) (Apache-2.0), [py7zr](https://pypi.org/project/py7zr/) (LGPL-2.1-or-later) and [questionary](https://pypi.org/project/questionary/) (MIT).
