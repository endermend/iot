"""Запуск выбранного режима IoT."""

import sys
from collections.abc import Sequence

from dishka import make_container

from iot.bootstrap import PublisherProvider, Runner, SettingsProvider, WorkerProvider


def main(argv: Sequence[str] | None = None) -> None:
    """Выбирает режим по первому аргументу, по умолчанию запускает worker."""
    args = sys.argv[1:] if argv is None else argv
    mode = args[0].upper() if args else ""
    if mode not in {"WORKER", "GENERATOR", "TEST"}:
        argument = args[0] if args else ""
        print(f"--> Режим не указан или не распознан ('{argument}'). Запуск WORKER по умолчанию...")
        mode = "WORKER"
    else:
        print(f"--> Запуск приложения в режиме {mode}...")
    provider = WorkerProvider() if mode == "WORKER" else PublisherProvider(mode == "GENERATOR")
    container = make_container(SettingsProvider(), provider)
    try:
        container.get(Runner)()
    finally:
        container.close()


if __name__ == "__main__":
    main()
