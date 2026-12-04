import os
import signal
import subprocess
import sys
import time
from pathlib import Path

stopping = False


def request_shutdown(_signum, _frame):
    global stopping
    stopping = True


def stop_processes(processes: list[subprocess.Popen]) -> None:
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        if process.poll() is not None:
            continue
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def main() -> int:
    signal.signal(signal.SIGTERM, request_shutdown)
    signal.signal(signal.SIGINT, request_shutdown)
    scraper_app_dir = os.environ.get('HACKATHON_SCRAPER_APP_DIR', 'services/hackathon-api/tools')
    if not Path(scraper_app_dir).is_dir():
        print(f'Python scraper app directory not found: {scraper_app_dir}', file=sys.stderr, flush=True)
        return 1

    os.environ.setdefault('HACKATHON_SCRAPER_URL', 'http://127.0.0.1:8080')
    port = os.environ.get('PORT', '3000')
    commands = [
        [sys.executable, '-m', 'uvicorn', 'service:app', '--app-dir', scraper_app_dir, '--host', '127.0.0.1', '--port', '8080'],
        [sys.executable, '-m', 'uvicorn', 'app.main:app', '--app-dir', '/app/backend', '--host', '0.0.0.0', '--port', port],
    ]
    processes: list[subprocess.Popen] = []
    try:
        for command in commands:
            processes.append(subprocess.Popen(command))
        while not stopping:
            for process in processes:
                code = process.poll()
                if code is not None:
                    print(f'A required service exited unexpectedly with code {code}.', file=sys.stderr, flush=True)
                    return code or 1
            time.sleep(0.5)
        return 0
    except OSError as exc:
        print(f'Could not start a required service: {exc}', file=sys.stderr, flush=True)
        return 1
    finally:
        stop_processes(processes)


if __name__ == '__main__':
    raise SystemExit(main())
