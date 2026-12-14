"""C 프로젝트 초기화 로직."""
from pathlib import Path

from stoke.prompts import _prompt_choice

def _select_c_standard() -> str:
    """C 표준 선택."""
    choices = ["c17", "c11", "c99", "c89"]
    standards = ["c17", "c11", "c99", "c89"]
    selected = _prompt_choice(
        "C standard",
        choices,
        default_index=0,
    )
    return standards[selected]

def _write_stoke_toml_c(
    path: Path,
    project_name: str,
    c_standard: str,
    lock_mode: str,
) -> None:
    """C 프로젝트용 stoke.toml 쓰기."""
    content = f'''[project]
name = "{project_name}"
version = "0.1.0"
lock_mode = "{lock_mode}"

[targets.{project_name}]
language = "c"
c_standard = "{c_standard}"
sources = ["**/*.c"]
'''
    path.write_text(content, encoding="utf-8")

def _write_example_c(project_root: Path) -> None:
    """C 예시 파일 생성."""
    src_dir = project_root / "src"
    src_dir.mkdir(parents=True, exist_ok=True)
    main_path = src_dir / "main.c"
    if not main_path.exists():
        main_path.write_text(
            '#include <stdio.h>\n'
            '\n'
            'int main(void) {\n'
            '    printf("Hello from stoke!\\n");\n'
            '    return 0;\n'
            '}\n',
            encoding="utf-8",
        )
