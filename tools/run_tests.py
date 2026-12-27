"""Запускает тестовые модули без доступа к рабочей БД и OpenRouter."""
import os
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
from unittest.mock import patch


def main():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    os.environ.update(
        DATABASE_URL="sqlite:///:memory:",
        OPENROUTER_API_KEY="test-key",
        PYTHON_DOTENV_DISABLED="1",
    )

    # В двух ручных сценариях действия выполняются уже при импорте.
    manual = {"test_agent", "test_create_task"}
    modules = sorted(
        path.stem for path in (root / "app").glob("test_*.py")
        if path.stem not in manual
    )
    if not modules:
        raise SystemExit("Тестовые модули не найдены")

    # Тест списка на сегодня вызывает модель напрямую. Остальные тесты
    # агента подменяют create() собственными ответами или ошибками.
    tool_call = SimpleNamespace(
        function=SimpleNamespace(name="list_today", arguments="{}")
    )
    message = SimpleNamespace(tool_calls=[tool_call], content=None)
    response = SimpleNamespace(choices=[SimpleNamespace(message=message)])
    with patch("openai.resources.chat.completions.Completions.create", return_value=response):
        for module in modules:
            print(f"Проверка app.{module}", flush=True)
            runpy.run_module(f"app.{module}", run_name="__main__")

    print(f"OK: пройдено тестовых модулей — {len(modules)}")


if __name__ == "__main__":
    main()
