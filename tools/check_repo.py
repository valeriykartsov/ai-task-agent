#!/usr/bin/env python3
"""Проверка витрины шаблона или созданного на его основе проекта.

Режим задаёт HTML-метка в корневом README. Для обоих режимов проверяем
общие файлы, роутер Claude, структуру README и секции спецификаций.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
REQUIRED_FILES = (
    ".gitignore",
    ".mcp.json",
    "AGENTS.md",
    "CLAUDE.md",
    "GLOSSARY.md",
    "Makefile",
    "README.md",
    ".github/pull_request_template.md",
    ".github/workflows/check.yml",
    "docs/workflow.md",
    "docs/adr/0001-adopt-template.md",
    "specs/README.md",
    "tools/check_repo.py",
)
SHOWCASE_MARKER = "<!-- agent-workflow-template: showcase -->"
PROJECT_TEMPLATE = ROOT / "docs/templates/README.project.md"
SHOWCASE_HEADERS = (
    "## Цикл работы",
    "## Компоненты",
    "## Как начать новый проект (Use this template)",
    "## Как внедрить в существующий проект",
)
PROJECT_HEADERS = (
    "## Архитектура",
    "## Быстрый старт",
    "## Структура",
    "## Принятые решения",
    "## Разработка",
)
SPEC_HEADERS = ("## Сценарий", "## Требования", "## Критерии готовности")
errors: list[str] = []


def check_required_files() -> None:
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"Отсутствует обязательный файл: {rel}")

    router = ROOT / "CLAUDE.md"
    if router.is_file() and router.read_bytes() not in (b"@AGENTS.md", b"@AGENTS.md\n"):
        errors.append("CLAUDE.md должен содержать ровно одну строку @AGENTS.md")


def read_sections(path: Path, headers: tuple[str, ...]) -> dict[str, list[tuple[str, str]]]:
    """Сохраняет строки разделов вместе с языком блока кода, если он указан."""
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.DOTALL)
    sections: dict[str, list[tuple[str, str]]] = {}
    current = ""
    fence = ""
    language = ""
    for line in text.splitlines():
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = ""
                language = ""
                continue
        else:
            opening = re.match(r"`{3,}|~{3,}", stripped)
            if opening:
                fence = opening.group()
                language = stripped[len(fence):].strip()
                continue
            heading = re.match(r"(#{1,6})(?:\s+|$)", stripped)
            if heading:
                if len(heading.group(1)) <= 2:
                    current = re.sub(r"\s+#+$", "", stripped)
                    sections.setdefault(current, [])
                continue

        if current and stripped:
            sections[current].append((language, stripped))

    rel = path.relative_to(ROOT)
    for header in headers:
        if header not in sections:
            errors.append(f"{rel}: нет секции '{header}'")
        elif not sections[header]:
            errors.append(f"{rel}: пустая секция '{header}'")
    return sections


def check_readme(path: Path, showcase: bool = False) -> None:
    rel = path.relative_to(ROOT)
    sections = read_sections(path, SHOWCASE_HEADERS if showcase else PROJECT_HEADERS)
    titles = [key for key in sections if key.startswith("# ")]
    if len(titles) != 1 or not sections[titles[0]]:
        errors.append(f"{rel}: нужны название проекта и описание перед первым разделом")

    if showcase:
        cycle = sections.get("## Цикл работы", [])
        if not any(lang == "mermaid" and line.startswith("flowchart ") for lang, line in cycle):
            errors.append(f"{rel}: в разделе «Цикл работы» нужна диаграмма Mermaid")
        return

    quickstart = sections.get("## Быстрый старт", [])
    for command in ("make install", "make check"):
        if not any(line.strip("`") == command for _, line in quickstart):
            errors.append(f"{rel}: в разделе «Быстрый старт» нужна команда {command}")

    if path == PROJECT_TEMPLATE:
        for section, placeholder in (
            ("# {{PROJECT_NAME}}", "{{ONE_LINE_PURPOSE}}"),
            ("## Архитектура", "{{ARCHITECTURE_OVERVIEW}}"),
            ("## Быстрый старт", "{{PREREQUISITES}}"),
            ("## Быстрый старт", "{{RUN_INSTRUCTIONS}}"),
            ("## Быстрый старт", "{{EXPECTED_RESULT}}"),
        ):
            if ("", placeholder) not in sections.get(section, []):
                errors.append(f"{rel}: нужен {placeholder} в разделе '{section}'")


def check_readmes() -> None:
    readme = ROOT / "README.md"
    if not readme.is_file():
        return
    showcase = SHOWCASE_MARKER in readme.read_text(encoding="utf-8").splitlines()
    check_readme(readme, showcase)
    if PROJECT_TEMPLATE.is_file():
        check_readme(PROJECT_TEMPLATE)
    elif showcase or PROJECT_TEMPLATE.exists():
        errors.append(f"Отсутствует обязательный файл: {PROJECT_TEMPLATE.relative_to(ROOT)}")


def check_specs() -> None:
    for spec in sorted((ROOT / "specs").glob("*.md")):
        if spec.name != "README.md" and spec.is_file():
            read_sections(spec, SPEC_HEADERS)


check_required_files()
check_readmes()
check_specs()

if errors:
    print("Ошибки:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)

print("OK: репозиторий целостен")
