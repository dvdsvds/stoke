"""stoke 패키지 매니저: 레시피 조회, 소스 다운로드(sha256 검증), 컴파일 결과 재사용.

레시피는 패키지마다 TOML 파일 하나 (저장소의 packages/ 폴더). 받은 소스와 컴파일 결과는
STOKE_HOME(기본 ~/.stoke) 아래에 두고 프로젝트끼리 공유.
"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import tomllib
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_REGISTRY = "https://raw.githubusercontent.com/dvdsvds/stoke/main/packages"
_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
_VERSION_RE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._+-]*$")


@dataclass
class Package:
    """레시피의 특정 버전 하나."""
    name: str
    version: str
    language: str
    url: str
    sha256: str
    root: str               # 압축 파일 안의 최상위 폴더
    include_dirs: list[str]
    sources: list[str]      # 비어 있으면 헤더 전용
    defines: list[str] = field(default_factory=list)            # 이 패키지를 쓰는 코드에도 적용
    dependencies: dict[str, str] = field(default_factory=dict)  # 이름 -> 검증된 버전


def validate_name(name: str) -> None:
    if not _NAME_RE.match(name):
        raise ValueError(f"Invalid package name '{name}': use lowercase letters, digits, '-' and '_'")


def validate_version(version: str) -> None:
    if not _VERSION_RE.match(version):
        raise ValueError(f"Invalid package version '{version}': give an exact version like \"12.2.1\"")


def stoke_home() -> Path:
    return Path(os.environ.get("STOKE_HOME") or Path.home() / ".stoke")


def _registry() -> str:
    return os.environ.get("STOKE_REGISTRY") or DEFAULT_REGISTRY


def _download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "stoke"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def _fetch_recipe(name: str) -> str:
    registry = _registry()
    if registry.startswith("https://"):
        url = f"{registry.rstrip('/')}/{name}.toml"
        try:
            return _download(url).decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise RuntimeError(f"Package '{name}' not found in {registry}")
            raise RuntimeError(f"Could not fetch {url}: {e}")
        except urllib.error.URLError as e:
            raise RuntimeError(f"Could not fetch {url}: {e.reason}")
    path = Path(registry) / f"{name}.toml"
    if not path.is_file():
        raise RuntimeError(f"Package '{name}' not found in {registry}")
    return path.read_text(encoding="utf-8")


def _version_key(version: str) -> list[int]:
    return [int(n) for n in re.findall(r"\d+", version)]


def _select(name: str, text: str, version: str) -> Package:
    data = tomllib.loads(text)
    entry = data["versions"][version]
    validate_version(version)
    package = Package(
        name=name,
        version=version,
        language=data.get("language", "cpp"),
        url=entry["url"],
        sha256=entry["sha256"].lower(),
        root=entry.get("root", ""),
        include_dirs=entry.get("include_dirs", data.get("include_dirs", ["include"])),
        sources=entry.get("sources", data.get("sources", [])),
        defines=entry.get("defines", data.get("defines", [])),
        dependencies=entry.get("dependencies", data.get("dependencies", {})),
    )
    for relative in [package.root, *package.include_dirs, *package.sources]:
        if Path(relative).is_absolute() or ".." in Path(relative).parts:
            raise RuntimeError(f"Recipe for '{name}' has an unsafe path: {relative}")
    if not package.url.startswith("https://"):
        raise RuntimeError(f"Recipe for '{name}' must use an https URL")
    return package


_CONSTRAINT_RE = re.compile(r"^(\^|>=|<=|>|<|=)?\s*(\d+(?:\.\d+)*)$")


def _padded(version: str) -> tuple[int, ...]:
    numbers = _version_key(version)
    return tuple(numbers + [0] * (4 - len(numbers)))


def validate_constraint(constraint: str) -> None:
    """"*", "1.2.3"(정확히), "^1.2", ">=1.2, <2" 형식."""
    if constraint.strip() == "*":
        return
    for part in constraint.split(","):
        if not _CONSTRAINT_RE.match(part.strip()):
            raise ValueError(
                f"Invalid version requirement '{constraint}': use \"1.2.3\", \"^1.2\", \">=1.2, <2\" or \"*\""
            )


def satisfies(version: str, constraint: str) -> bool:
    if constraint.strip() == "*":
        return True
    actual = _padded(version)
    for part in constraint.split(","):
        operator, wanted_text = _CONSTRAINT_RE.match(part.strip()).groups()
        wanted = _padded(wanted_text)
        if operator == "^":
            # 호환 범위: 같은 메이저 (0.x는 같은 마이너)
            same = 1 if wanted[0] else 2
            matched = actual >= wanted and actual[:same] == wanted[:same]
        else:
            matched = {
                None: actual == wanted, "=": actual == wanted,
                ">=": actual >= wanted, "<=": actual <= wanted,
                ">": actual > wanted, "<": actual < wanted,
            }[operator]
        if not matched:
            return False
    return True


class Conflict(RuntimeError):
    pass


def _recipe(name: str, refresh: bool) -> str:
    """레시피 원문. refresh가 아니면 받아 둔 것을 써서 네트워크 없이 동작."""
    validate_name(name)
    cached = stoke_home() / "recipes" / f"{name}.toml"
    if not refresh and cached.is_file():
        return cached.read_text(encoding="utf-8")
    text = _fetch_recipe(name)
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_text(text, encoding="utf-8")
    return text


def _solve(requirements: dict, chosen: dict, preferred: dict, load) -> dict:
    """requirements: 이름 -> [(조건, 요구한 쪽)]. 모두 만족하는 {이름: Package} 반환."""
    pending = sorted(name for name in requirements if name not in chosen)
    if not pending:
        return chosen
    name = pending[0]
    text = load(name)
    versions = sorted(tomllib.loads(text).get("versions", {}), key=_padded, reverse=True)
    if preferred.get(name) in versions:   # lock에 있는 버전 우선
        versions.remove(preferred[name])
        versions.insert(0, preferred[name])

    wanted = requirements[name]
    candidates = [v for v in versions if all(satisfies(v, c) for c, _ in wanted)]
    failure = None
    for version in candidates:
        package = _select(name, text, version)
        owner = f"{name} {version}"
        extended = {key: list(value) for key, value in requirements.items()}
        broken = None
        for dep, constraint in package.dependencies.items():
            validate_constraint(constraint)
            extended.setdefault(dep, []).append((constraint, owner))
            if dep in chosen and not satisfies(chosen[dep].version, constraint):
                broken = Conflict(f"{owner} needs {dep} {constraint}, but {dep} {chosen[dep].version} is selected")
        if broken:
            failure = broken
            continue
        try:
            return _solve(extended, {**chosen, name: package}, preferred, load)
        except Conflict as e:
            failure = e

    if failure is not None:
        raise failure
    needs = "\n".join(f"  {source} needs {name} {constraint}" for constraint, source in wanted)
    raise Conflict(f"No version of {name} satisfies all requirements:\n{needs}\n  available: {', '.join(versions)}")


def resolve(requested: dict[str, str], preferred: dict[str, str] | None = None, refresh: bool = False) -> list[Package]:
    """[dependencies]와 레시피의 의존성을 모두 만족하는 버전 조합을 찾음 (패키지마다 버전 하나).

    가능한 한 preferred(lock)의 버전, 그다음 최신 버전. 안 되면 다른 버전으로 되돌아가 다시 시도.
    """
    requirements = {}
    for name, constraint in requested.items():
        validate_name(name)
        validate_constraint(constraint)
        requirements[name] = [(constraint, "stoke.toml")]

    def attempt(fresh: bool) -> dict:
        texts: dict[str, str] = {}

        def load(name: str) -> str:
            if name not in texts:
                texts[name] = _recipe(name, fresh)
            return texts[name]

        return _solve(requirements, {}, preferred or {}, load)

    try:
        chosen = attempt(refresh)
    except Conflict as e:
        if refresh:
            raise RuntimeError(f"Version conflict: {e}")
        try:   # 받아 둔 레시피가 오래됐을 수 있음
            chosen = attempt(True)
        except Conflict as again:
            raise RuntimeError(f"Version conflict: {again}")
    return [chosen[name] for name in sorted(chosen)]


def fetch_source(package: Package) -> Path:
    """소스를 받아 sha256 확인 후 풀고, 패키지 최상위 폴더 반환."""
    target = stoke_home() / "packages" / "src" / package.name / f"{package.version}-{package.sha256[:12]}"
    if not target.is_dir():
        print(f"Downloading {package.name} {package.version}...")
        try:
            data = _download(package.url)
        except urllib.error.URLError as e:
            raise RuntimeError(f"Could not download {package.url}: {e}")
        actual = hashlib.sha256(data).hexdigest()
        if actual != package.sha256:
            raise RuntimeError(
                f"Checksum mismatch for {package.name} {package.version}\n"
                f"  expected {package.sha256}\n"
                f"  got      {actual}"
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            archive = Path(temp) / "source.zip"
            archive.write_bytes(data)
            unpacked = Path(temp) / "unpacked"
            with zipfile.ZipFile(archive) as zf:
                zf.extractall(unpacked)
            try:
                unpacked.rename(target)
            except OSError:
                if not target.is_dir():   # 다른 프로세스가 먼저 만든 게 아니면 실패
                    raise
    return target / package.root


def build_objects(
    package: Package,
    compiler,
    standard: str | None,
    flags: list[str],
    env: dict | None = None,
    include_dirs: list[Path] = (),
) -> list[Path]:
    """패키지 소스를 오브젝트로 컴파일. 같은 컴파일러/옵션이면 이전 결과 재사용."""
    if not package.sources:
        return []
    source_root = fetch_source(package)
    is_msvc = compiler.family == "msvc"
    includes = [source_root / d for d in package.include_dirs] + list(include_dirs)
    key_data = [
        compiler.family, compiler.version, str(compiler.executable), standard, flags,
        package.sha256, package.sources, [str(d) for d in includes],
    ]
    key = hashlib.sha256(json.dumps(key_data).encode("utf-8")).hexdigest()[:16]
    output = stoke_home() / "packages" / "build" / package.name / package.version / key
    suffix = ".obj" if is_msvc else ".o"
    names = [f"{index}_{Path(source).stem}{suffix}" for index, source in enumerate(package.sources)]
    if output.is_dir():
        return [output / name for name in names]

    print(f"Building {package.name} {package.version}...")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp) / "objects"
        work.mkdir()

        def compile_one(pair: tuple[str, str]) -> str | None:
            source, name = pair
            if is_msvc:
                cmd = [str(compiler.executable), "/nologo", "/utf-8", "/EHsc"]
                cmd += [f"/std:{standard}"] if standard else []
                cmd += flags + [f"/I{d}" for d in includes]
                cmd += ["/c", str(source_root / source), f"/Fo{work / name}"]
            else:
                cmd = [str(compiler.executable)]
                cmd += [f"-std={standard}"] if standard else []
                cmd += flags
                for d in includes:
                    cmd += ["-I", str(d)]
                cmd += ["-c", str(source_root / source), "-o", str(work / name)]
            proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace", env=env)
            return None if proc.returncode == 0 else (proc.stderr.strip() or proc.stdout.strip())

        with ThreadPoolExecutor() as executor:
            errors = [e for e in executor.map(compile_one, zip(package.sources, names)) if e]
        if errors:
            raise RuntimeError(f"Failed to build {package.name} {package.version}:\n{errors[0]}")
        try:
            work.rename(output)
        except OSError:
            if not output.is_dir():
                raise
    return [output / name for name in names]
