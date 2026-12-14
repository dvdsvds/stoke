"""stoke.toml 수정 유틸리티. tomllib은 읽기 전용이라 정규식으로 섹션을 찾아 수정."""
import re
from pathlib import Path

_VALID_TOML_BARE_KEY = re.compile(r"^[A-Za-z0-9_-]+$")

def add_workspace_member(toml_path: Path, member_name: str) -> None:
    """[workspace] 섹션의 members 목록에 이름 추가 (이미 있으면 아무것도 안 함)."""
    if not _VALID_TOML_BARE_KEY.match(member_name):
        raise ValueError(
            f"invalid member name '{member_name}': only letters, digits, '-' and '_' allowed"
        )

    content = toml_path.read_text(encoding="utf-8")

    section_match = re.search(r"^\[workspace\]\s*$", content, re.MULTILINE)
    if section_match is None:
        if not content.endswith("\n"):
            content += "\n"
        content += f'\n[workspace]\nmembers = ["{member_name}"]\n'
        toml_path.write_text(content, encoding="utf-8")
        return

    members_match = re.search(
        r"^members[ \t]*=[ \t]*\[(.*?)\][ \t]*$", content[section_match.end():], re.MULTILINE | re.DOTALL,
    )
    if members_match is None:
        # 섹션은 있는데 members 키가 없는 드문 케이스 -- 섹션 헤더 바로 뒤에 추가
        insert_at = section_match.end()
        content = content[:insert_at] + f'\nmembers = ["{member_name}"]\n' + content[insert_at:]
        toml_path.write_text(content, encoding="utf-8")
        return

    existing_raw = members_match.group(1)
    existing_names = re.findall(r'"([^"]*)"', existing_raw)
    if member_name in existing_names:
        return

    existing_names.append(member_name)
    new_list = ", ".join(f'"{n}"' for n in existing_names)
    abs_start = section_match.end() + members_match.start()
    abs_end = section_match.end() + members_match.end()
    content = content[:abs_start] + f"members = [{new_list}]" + content[abs_end:]
    toml_path.write_text(content, encoding="utf-8")


def _dependencies_section(content: str) -> tuple[int, int] | None:
    """[dependencies] 헤더 끝과 다음 섹션 시작 위치."""
    header = re.search(r"^\[dependencies\][ \t]*(#.*)?$", content, re.MULTILINE)
    if header is None:
        return None
    following = re.search(r"^\[", content[header.end():], re.MULTILINE)
    end = header.end() + following.start() if following else len(content)
    return header.end(), end


def set_dependency(toml_path: Path, name: str, version: str) -> None:
    """[dependencies]에 name = "version" 추가/교체."""
    content = toml_path.read_text(encoding="utf-8")
    line = f'{name} = "{version}"'
    section = _dependencies_section(content)
    if section is None:
        content = content.rstrip("\n") + f"\n\n[dependencies]\n{line}\n"
    else:
        start, end = section
        body = content[start:end]
        pattern = re.compile(rf"^{re.escape(name)}[ \t]*=.*$", re.MULTILINE)
        if pattern.search(body):
            body = pattern.sub(line, body)
        else:
            body = body.rstrip("\n") + f"\n{line}\n" + ("\n" if end < len(content) else "")
        content = content[:start] + body + content[end:]
    toml_path.write_text(content, encoding="utf-8")


def remove_dependency(toml_path: Path, name: str) -> bool:
    """[dependencies]에서 name 제거. 없었으면 False."""
    content = toml_path.read_text(encoding="utf-8")
    section = _dependencies_section(content)
    if section is None:
        return False
    start, end = section
    body, count = re.subn(rf"^{re.escape(name)}[ \t]*=.*\n?", "", content[start:end], flags=re.MULTILINE)
    if count == 0:
        return False
    if body.strip():
        content = content[:start] + body + content[end:]
    else:   # 빈 [dependencies] 헤더는 남기지 않음
        header_start = content.rfind("[dependencies]", 0, start)
        content = (content[:header_start] + content[end:]).rstrip("\n") + "\n"
    toml_path.write_text(content, encoding="utf-8")
    return True
