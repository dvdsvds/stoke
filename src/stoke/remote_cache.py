"""원격/공유 빌드 캐시 -- 디렉토리 공유(STOKE_REMOTE_CACHE_DIR) 또는 HTTP 서버(STOKE_REMOTE_CACHE_URL).

둘 다 헤더까지 content-hash로 검증하고, 어떤 실패든(네트워크 오류, 디스크 오류, 인증 실패, 서버 다운) 조용히
캐시 미스로 취급함 -- 원격 캐시는 있으면 빠르고 없어도 빌드가 깨지면 안 됨(fail open).
"""
import hashlib
import json
import os
import threading
import urllib.error
import urllib.request
from pathlib import Path

from stoke.cache import get_file_stat, FileStat
from stoke.http_utils import basic_auth_headers

_HTTP_TIMEOUT = 10

class DirCacheBackend:
    """STOKE_REMOTE_CACHE_DIR -- 네트워크 드라이브 등 공유 디렉토리."""
    def __init__(self, path: Path):
        self.path = path

class HttpCacheBackend:
    """STOKE_REMOTE_CACHE_URL -- HTTP로 접근하는 캐시 서버 (사내망 밖 원격 팀/클라우드 CI용)."""
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        user = os.environ.get("STOKE_REMOTE_CACHE_USER")
        password = os.environ.get("STOKE_REMOTE_CACHE_PASSWORD")
        self.headers = basic_auth_headers(user, password)

def get_remote_cache_backend() -> DirCacheBackend | HttpCacheBackend | None:
    """STOKE_REMOTE_CACHE_URL이 있으면 HTTP, 없으면 STOKE_REMOTE_CACHE_DIR, 둘 다 없으면 None."""
    url = os.environ.get("STOKE_REMOTE_CACHE_URL")
    if url:
        return HttpCacheBackend(url)
    dir_value = os.environ.get("STOKE_REMOTE_CACHE_DIR")
    return DirCacheBackend(Path(dir_value)) if dir_value else None

def compute_fingerprint(source_content_hash: str, compiler_id: str, flags: list[str]) -> str:
    """소스 내용 해시 + 컴파일러 식별자 + 컴파일 플래그로 캐시 키 계산."""
    parts = [source_content_hash, compiler_id] + sorted(flags)
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()

# ============================================================
# 오브젝트 파일 캐시 (C/C++ -- 단일 파일 하나 + 헤더 매니페스트)
# ============================================================

def try_fetch(
    backend: DirCacheBackend | HttpCacheBackend, fingerprint: str, obj_path: Path, project_root: Path
) -> dict[str, FileStat] | None:
    """원격 캐시에서 오브젝트 파일을 가져오기 시도. 헤더 불일치/캐시 없음/실패는 전부 None(미스)."""
    if isinstance(backend, HttpCacheBackend):
        obj_bytes = _http_get(backend, f"objects/{fingerprint}.o")
        headers_bytes = _http_get(backend, f"objects/{fingerprint}.headers.json")
    else:
        obj_bytes = _read_file(backend.path / f"{fingerprint}.o")
        headers_bytes = _read_file(backend.path / f"{fingerprint}.headers.json")

    if obj_bytes is None or headers_bytes is None:
        return None

    try:
        recorded_headers = json.loads(headers_bytes)
    except json.JSONDecodeError:
        return None

    header_stats: dict[str, FileStat] = {}
    for rel_path_str, recorded_hash in recorded_headers.items():
        header_path = project_root / rel_path_str
        if not header_path.exists():
            return None
        current_stat = get_file_stat(header_path)
        if current_stat.content_hash != recorded_hash:
            return None
        header_stats[str(header_path)] = current_stat

    try:
        obj_path.parent.mkdir(parents=True, exist_ok=True)
        obj_path.write_bytes(obj_bytes)
    except OSError:
        return None

    return header_stats

def store(
    backend: DirCacheBackend | HttpCacheBackend,
    fingerprint: str,
    obj_path: Path,
    header_stats: dict[str, FileStat],
    project_root: Path,
) -> None:
    """컴파일 성공 직후 오브젝트+헤더 해시를 원격 캐시에 업로드 (실패해도 조용히 무시)."""
    recorded_headers = {}
    for path_str, stat in header_stats.items():
        try:
            rel = str(Path(path_str).relative_to(project_root))
        except ValueError:
            continue  # 프로젝트 밖 헤더(시스템 헤더 등) -> 매니페스트에 안 남김
        recorded_headers[rel] = stat.content_hash
    headers_bytes = json.dumps(recorded_headers).encode("utf-8")

    try:
        obj_bytes = obj_path.read_bytes()
    except OSError:
        return

    if isinstance(backend, HttpCacheBackend):
        _http_put(backend, f"objects/{fingerprint}.o", obj_bytes)
        _http_put(backend, f"objects/{fingerprint}.headers.json", headers_bytes)
    else:
        _write_file_atomic(backend.path, f"{fingerprint}.o", obj_bytes)
        _write_file_atomic(backend.path, f"{fingerprint}.headers.json", headers_bytes)


# ============================================================
# DirCacheBackend 구현 (기존 디렉토리 공유 방식)
# ============================================================

def _read_file(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None

def _atomic_tmp_path(cache_dir: Path, name: str) -> Path:
    # pid만으로는 같은 프로세스 안의 여러 스레드(예: 스레딩 HTTP 서버)가 충돌할 수 있어 thread id도 섞음.
    return cache_dir / f"{name}.tmp-{os.getpid()}-{threading.get_ident()}"

def _write_file_atomic(cache_dir: Path, name: str, data: bytes) -> None:
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = _atomic_tmp_path(cache_dir, name)
        tmp.write_bytes(data)
        tmp.replace(cache_dir / name)
    except OSError:
        pass

def stream_to_atomic_tmp(cache_dir: Path, name: str, stream, length: int, chunk_size: int = 1 << 20) -> Path:
    """stream에서 length바이트를 청크 단위로 읽어 임시 파일에 씀 (본문 전체를 메모리에 올리지 않음).
    반환된 임시 파일 경로를 최종 이름으로 바꾸는 건 호출자 책임 -- write-once 검사처럼 rename 직전에
    호출자가 추가로 확인해야 하는 경우가 있어서 여기서 바로 replace하지 않음."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp = _atomic_tmp_path(cache_dir, name)
    remaining = length
    with open(tmp, "wb") as f:
        while remaining > 0:
            chunk = stream.read(min(chunk_size, remaining))
            if not chunk:
                break
            f.write(chunk)
            remaining -= len(chunk)
    return tmp


# ============================================================
# HttpCacheBackend 구현
# ============================================================

def _http_get(backend: HttpCacheBackend, path: str) -> bytes | None:
    req = urllib.request.Request(f"{backend.base_url}/{path}", headers=backend.headers)
    try:
        with urllib.request.urlopen(req, timeout=_HTTP_TIMEOUT) as response:
            return response.read()
    except Exception:
        return None  # 404/네트워크 오류/타임아웃/인증 실패 -- 전부 캐시 미스로 취급 (fail open)

def _http_put(backend: HttpCacheBackend, path: str, data: bytes) -> None:
    req = urllib.request.Request(
        f"{backend.base_url}/{path}", data=data, method="PUT",
        headers={**backend.headers, "Content-Type": "application/octet-stream"},
    )
    try:
        urllib.request.urlopen(req, timeout=_HTTP_TIMEOUT)
    except Exception:
        pass  # 업로드 실패해도 로컬 빌드 결과는 이미 있으니 조용히 무시
