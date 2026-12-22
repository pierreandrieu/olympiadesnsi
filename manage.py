#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    module = "olympiadesnsi.settings"
    if "DJANGO_SETTINGS_MODULE" not in os.environ and sys.argv[1:2] == ["test"]:
        from pathlib import Path

        from dotenv import dotenv_values

        cle = "OLYMPIADES_TEST_DB_PASSWORD"
        if os.environ.get(cle) or dotenv_values(Path(__file__).with_name(".env")).get(cle):
            module = "olympiadesnsi.settings_tests"

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", module)
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
