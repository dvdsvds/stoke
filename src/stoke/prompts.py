"""대화형 입력 프롬프트 공통 헬퍼. TTY면 questionary TUI, 아니면(CI 등) 번호 입력으로 폴백."""
from __future__ import annotations

import re
import sys
from pathlib import Path

def _short_choice_label(choice: str) -> str:
    """선택지 문자열에서 설명 부분을 뺀 짧은 이름만 뽑아낸다."""
    if " - " in choice:
        return choice.split(" - ", 1)[0].rstrip()
    return re.split(r"\s{2,}", choice, maxsplit=1)[0].rstrip()

try:
    import questionary
    from questionary import Style
    from prompt_toolkit import Application
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout.containers import HSplit, VSplit, Window
    from prompt_toolkit.layout.layout import Layout
    from prompt_toolkit.styles import Style as PTStyle
    from prompt_toolkit.utils import get_cwidth
    from prompt_toolkit.widgets import Label, TextArea
    from prompt_toolkit.widgets.base import Border as _PTBorder
    from questionary.prompts import common as _questionary_common
    from questionary.prompts.common import InquirerControl as _InquirerControl

    # questionary의 선택 목록은 현재 커서가 있는 항목에 "[SetCursorPosition]"
    # 토큰을 심어서, 매 프레임마다 터미널의 실제(네이티브) 커서를 그 위치로
    # 강제 이동시킨다. 이 네이티브 커서가 일부 터미널에서 해당 줄 전체를
    # 흰 배경 블록으로 그려버리고, 커서를 옮겨도 이전 위치에 남는 버그를
    # 일으켜서 -- 토큰 자체를 걸러내 네이티브 커서가 표시되지 않게 만든다.
    _original_get_choice_tokens = _InquirerControl._get_choice_tokens

    def _get_choice_tokens_no_cursor(self):
        return [
            token
            for token in _original_get_choice_tokens(self)
            if token[0] != "[SetCursorPosition]"
        ]

    _InquirerControl._get_choice_tokens = _get_choice_tokens_no_cursor

    # questionary는 select()의 default 항목을 커서 위치와 무관하게 영구히
    # "class:selected"로 표시하는데, prompt_toolkit 기본 스타일이
    # selected = reverse라서 이게 흰 배경(리버스 비디오)으로 렌더링되고
    # 커서를 옮겨도 default 항목에 계속 남아있는 문제가 있었다.
    # checkbox의 실제 체크 상태(choice.checked)만 selected로 남기고,
    # select()의 "이게 default였다" 표시는 없앤다 -- 커서 위치 표시는
    # highlighted 스타일 하나로만 하면 충분하다.
    def _is_selected_checked_only(self, choice):
        return choice.checked

    _InquirerControl._is_selected = _is_selected_checked_only

    # select()에서 선택을 마치면 목록이 사라지고 "? 질문 답변" 한 줄만 남는데,
    # 이때 questionary는 답변으로 목록에 보여줬던 설명 포함 전체 문구를 그대로
    # 쓴다. 목록에서는 설명까지 다 보이게 두고, 답변 줄에는 짧은 이름만 남도록
    # 그 한 줄을 만드는 함수를 감싸서 마지막 answer 토큰만 교체한다.
    _original_create_inquirer_layout = _questionary_common.create_inquirer_layout

    def _create_inquirer_layout_short_answer(ic, get_prompt_tokens, **kwargs):
        def _get_prompt_tokens_short_answer():
            tokens = get_prompt_tokens()
            if tokens and tokens[-1][0] == "class:answer":
                style, text = tokens[-1]
                tokens[-1] = (style, _short_choice_label(text))
            return tokens

        return _original_create_inquirer_layout(
            ic, _get_prompt_tokens_short_answer, **kwargs
        )

    _questionary_common.create_inquirer_layout = _create_inquirer_layout_short_answer

    # 기본 각진 모서리(┌┐└┘) 대신 둥근 모서리(╭╮╰╯) 사용 -- gum 스타일
    _PTBorder.TOP_LEFT = "╭"
    _PTBorder.TOP_RIGHT = "╮"
    _PTBorder.BOTTOM_LEFT = "╰"
    _PTBorder.BOTTOM_RIGHT = "╯"

    # 커서(highlighted)와 checkbox 체크 항목(selected)은 로고 색(주황) 배경으로
    # 표시한다. noreverse를 명시하는 이유: prompt_toolkit 기본 스타일이
    # highlighted/selected에 reverse를 깔아두는 경우가 있어, 커스텀 배경색을
    # 줘도 리버스 비디오가 우선 적용되며 흰 배경으로 보이는 문제가 있었다.
    _QUESTIONARY_STYLE = Style([
        ("qmark", "fg:#5f87ff bold"),
        ("question", "bold"),
        ("highlighted", "bg:#ff8710 fg:#000000 bold noreverse"),
        ("selected", "bg:#ff8710 fg:#000000 bold noreverse"),
        ("answer", "fg:#ff8710 bold"),
    ])
    _POINTER = None
    # 텍스트 입력용 테두리 박스 스타일 (로고 오렌지색과 통일)
    _BOX_STYLE = PTStyle.from_dict({
        "frame.border": "fg:#ff8710",
        "frame.label": "fg:#ff8710 bold",
    })
    _HAS_QUESTIONARY = True
except ImportError:
    _HAS_QUESTIONARY = False

def _border_fill(char: str, width: int | None = None) -> Window:
    return Window(width=width, height=1, char=char, style="class:frame.border")

def _boxed_container(text_area: TextArea, title: str, width: int) -> HSplit:
    """제목은 윗 테두리에, 입력은 그 아랫줄에 (커서를 제목 첫 글자 밑에 정렬)."""
    top = VSplit(
        [
            _border_fill(_PTBorder.TOP_LEFT, width=1),
            _border_fill(_PTBorder.HORIZONTAL, width=1),
            Label(f" {title} ", style="class:frame.label", dont_extend_width=True),
            _border_fill(_PTBorder.HORIZONTAL),
            _border_fill(_PTBorder.TOP_RIGHT, width=1),
        ],
        height=1,
    )
    middle = VSplit(
        [
            _border_fill(_PTBorder.VERTICAL, width=1),
            _border_fill(" ", width=2),
            text_area,
            _border_fill(_PTBorder.VERTICAL, width=1),
        ],
        padding=0,
    )
    bottom = VSplit(
        [
            _border_fill(_PTBorder.BOTTOM_LEFT, width=1),
            _border_fill(_PTBorder.HORIZONTAL),
            _border_fill(_PTBorder.BOTTOM_RIGHT, width=1),
        ],
        height=1,
    )
    return HSplit([top, middle, bottom], width=width, style="class:frame")

def _prompt_boxed(question: str, default: str = "") -> str | None:
    """gum 스타일 테두리 박스 안에 텍스트 입력. Ctrl-C면 None 반환."""
    text_area = TextArea(text=default, multiline=False)
    text_area.buffer.cursor_position = len(default)
    kb = KeyBindings()

    @kb.add("enter")
    def _submit(event) -> None:
        event.app.exit(result=text_area.text)

    @kb.add("c-c")
    def _cancel(event) -> None:
        event.app.exit(result=None)

    box_width = max(len(question) + 6, get_cwidth(default) + 10, 35)
    box = _boxed_container(text_area, question, box_width)
    left_pad = Window(width=1)  # 박스를 왼쪽 끝에서 한 칸 띄움
    app = Application(
        layout=Layout(VSplit([left_pad, box])),
        key_bindings=kb,
        style=_BOX_STYLE,
        full_screen=False,
    )
    return app.run()

def _use_tui() -> bool:
    """화살표 키 TUI를 쓸 수 있는 환경인지: questionary 설치 + 실제 tty."""
    return _HAS_QUESTIONARY and sys.stdin.isatty() and sys.stdout.isatty()

def _abort_on_cancel(answer):
    """questionary는 Ctrl-C/ESC 시 None을 반환한다."""
    if answer is None:
        print("Aborted.")
        sys.exit(1)
    return answer

def _prompt(question: str, default: str | None = None) -> str:
    """텍스트 입력 받기. 빈 입력이면 default 반환."""
    if _use_tui():
        answer = _abort_on_cancel(_prompt_boxed(question, default or "")).strip()
        if not answer and default is not None:
            return default
        return answer
    if default:
        prompt = f"{question} [{default}]: "
    else:
        prompt = f"{question}: "
    answer = input(prompt).strip()
    if not answer and default is not None:
        return default
    return answer

_VALID_PROJECT_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")

def _sanitize_project_name(name: str, fallback: str = "myapp") -> str:
    """프로젝트 이름을 안전한 charset(영문자로 시작, 이후 영숫자/-/_)으로 강제 변환."""
    if _VALID_PROJECT_NAME.match(name):
        return name[:64]
    sanitized = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-_")
    if not sanitized or not sanitized[0].isalpha():
        sanitized = "app-" + sanitized if sanitized else fallback
    return sanitized[:64] or fallback

_VALID_GO_MODULE = re.compile(r"^[A-Za-z0-9_./-]+$")

def sanitize_go_module_name(name: str, fallback: str) -> str:
    """Go 모듈 경로는 슬래시/점을 정상적으로 쓰므로, 문자열 리터럴을 깨는 문자만 걸러냄."""
    stripped = name.strip()
    if stripped and _VALID_GO_MODULE.match(stripped):
        return stripped
    sanitized = re.sub(r"[^A-Za-z0-9_./-]+", "-", stripped).strip("-/")
    return sanitized or fallback

def resolve_project_name(default_name: str = "myapp") -> tuple[str, bool]:
    """프로젝트 이름 프롬프트. 반환: (project_name, cwd가 비어있었는지)"""
    cwd = Path.cwd()
    is_empty = not any(cwd.iterdir())
    default = _sanitize_project_name(cwd.name if is_empty else default_name, default_name)
    raw_name = _prompt("Project name", default)
    project_name = _sanitize_project_name(raw_name, default_name)
    if project_name != raw_name:
        print(f"Note: project name sanitized to '{project_name}' (letters/digits/-/_ only, must start with a letter)")
    return project_name, is_empty

def resolve_project_dir(default_name: str = "myapp") -> tuple[str, Path, bool]:
    """이름 프롬프트 + 디렉토리 생성. 반환: (project_name, project_path, is_empty)."""
    project_name, is_empty = resolve_project_name(default_name)
    cwd = Path.cwd()
    if is_empty:
        return project_name, cwd, True
    project_path = cwd / project_name
    if project_path.exists():
        print(f"Error: directory '{project_name}' already exists", file=sys.stderr)
        sys.exit(1)
    project_path.mkdir()
    return project_name, project_path, False

def _prompt_choice(question: str, choices: list[str], default_index: int = 0) -> int:
    """선택지 중 하나를 고르게 하고 0-indexed로 반환 (TUI는 화살표, 폴백은 번호 입력)."""
    if _use_tui():
        # 일부 터미널에서 네이티브 텍스트 커서(깜빡이는 블록)가 첫 항목에
        # 고정되어 보이는 문제를 막기 위해 선택 중엔 커서를 숨긴다.
        sys.stdout.write("\033[?25l")
        sys.stdout.flush()
        try:
            answer = _abort_on_cancel(
                questionary.select(
                    question,
                    choices=choices,
                    default=choices[default_index],
                    style=_QUESTIONARY_STYLE,
                    pointer=_POINTER,
                    instruction=" ",
                ).ask()
            )
        finally:
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()
        return choices.index(answer)
    print(f"\n{question}")
    for i, choice in enumerate(choices, start=1):
        marker = " (default)" if (i - 1) == default_index else ""
        print(f"  {i}. {choice}{marker}")
    while True:
        answer = input(f"Select [1-{len(choices)}, default {default_index + 1}]: ").strip()
        if not answer:
            return default_index
        if not answer.isdigit():
            print(f"  Please enter a number between 1 and {len(choices)}")
            continue
        num = int(answer)
        if 1 <= num <= len(choices):
            return num - 1
        print(f"  Please enter a number between 1 and {len(choices)}")

def _prompt_checkbox(question: str, choices: list[str], checked_by_default: bool = True) -> list[str]:
    """여러 개 고르게 하고 고른 것들을 리스트로 반환 (TUI는 스페이스바 체크박스, 폴백은 번호 여러 개/'a' 입력)."""
    if not choices:
        return []
    if _use_tui():
        sys.stdout.write("\033[?25l")
        sys.stdout.flush()
        try:
            answer = _abort_on_cancel(
                questionary.checkbox(
                    question,
                    choices=[questionary.Choice(c, checked=checked_by_default) for c in choices],
                    style=_QUESTIONARY_STYLE,
                    pointer=_POINTER,
                ).ask()
            )
        finally:
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()
        return answer
    print(f"\n{question}")
    for i, choice in enumerate(choices, start=1):
        print(f"  {i}. {choice}")
    while True:
        answer = input(f"Select numbers separated by spaces, or 'a' for all [a]: ").strip()
        if not answer or answer.lower() == "a":
            return list(choices)
        indices = answer.split()
        if all(i.isdigit() and 1 <= int(i) <= len(choices) for i in indices):
            return [choices[int(i) - 1] for i in indices]
        print(f"  Please enter numbers between 1 and {len(choices)}, space-separated, or 'a' for all")

def _prompt_yes_no(question: str, default: bool = True) -> bool:
    """예/아니오 입력."""
    if _use_tui():
        return _abort_on_cancel(
            questionary.confirm(question, default=default, style=_QUESTIONARY_STYLE).ask()
        )
    default_str = "Y/n" if default else "y/N"
    while True:
        answer = input(f"{question} [{default_str}]: ").strip().lower()
        if not answer:
            return default
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please enter y or n.")
