#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    venv_python = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'venv',
        'Scripts',
        'python.exe',
    )
    if (
        os.path.exists(venv_python)
        and os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(venv_python)
        and not os.environ.get('WORKEASE_SKIP_VENV')
    ):
        import subprocess
        env = os.environ.copy()
        env['WORKEASE_SKIP_VENV'] = '1'
        result = subprocess.run([venv_python] + sys.argv, env=env)
        sys.exit(result.returncode)

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workease.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
