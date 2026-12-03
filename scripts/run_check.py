import shlex
import subprocess
import sys
from pathlib import Path


def main() -> int:
    title = sys.argv[1]
    command = sys.argv[2:]
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    output = result.stdout
    sys.stdout.write(output)
    report = Path("reports/factual.md")
    report.parent.mkdir(parents=True, exist_ok=True)
    with report.open("a", encoding="utf-8") as stream:
        if report.stat().st_size == 0:
            stream.write("# Static analysis report\n\n")
        stream.write(f"## {title}\n\n")
        stream.write(f"Command: `{shlex.join(command)}`  \n")
        stream.write(f"Exit code: `{result.returncode}`\n\n")
        stream.write(f"```text\n{output.rstrip()}\n```\n\n")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
