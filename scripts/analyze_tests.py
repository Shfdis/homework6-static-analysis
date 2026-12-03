import re
import shlex
import subprocess
import sys
from pathlib import Path

SYSTEM_TEST = "tests/ru/hse/client/TestServerClientSystem.py"
MOCK_TESTS = {
    "tests/ru/hse/client/TestServerlessAccountManagerAuth.py",
    "tests/ru/hse/client/TestServerlessAccountModuleData.py",
    "tests/ru/hse/client/TestServerlessClientIntegrationAuth.py",
    "tests/ru/hse/client/TestServerlessClientIntegrationData.py",
}
ALL_TESTS = MOCK_TESTS | {SYSTEM_TEST}


def run(name: str, command: list[str]) -> tuple[int, str]:
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    sys.stdout.write(result.stdout)
    report = Path("reports/factual.md")
    report.parent.mkdir(parents=True, exist_ok=True)
    with report.open("a", encoding="utf-8") as stream:
        if report.stat().st_size == 0:
            stream.write("# Static analysis report\n\n")
        stream.write(f"## {name}\n\n")
        stream.write(f"Command: `{shlex.join(command)}`  \n")
        stream.write(f"Analyzer exit code: `{result.returncode}`\n\n")
        stream.write(f"```text\n{result.stdout.rstrip()}\n```\n\n")
    return result.returncode, result.stdout


def line_at(path: str, number: str) -> str:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return lines[int(number) - 1].strip()


def classify_vulture(code: int, output: str) -> list[str]:
    unknown = []
    if code not in (0, 3):
        unknown.append(f"exit code {code}")
    for finding in output.splitlines():
        match = re.fullmatch(
            r"(tests/[^:]+):(\d+): (.+) \((\d+)% confidence\)", finding
        )
        if match is None:
            unknown.append(finding)
            continue
        path, number, message, _ = match.groups()
        source = line_at(path, number)
        fixture = path == SYSTEM_TEST
        if fixture and message == "unused method 'server_for_tests'":
            lines = Path(path).read_text(encoding="utf-8").splitlines()
            index = int(number) - 1
            decorated = (
                source.startswith("@pytest.fixture")
                and index + 1 < len(lines)
                and lines[index + 1].strip().startswith("def server_for_tests(")
            ) or (
                source.startswith("def server_for_tests(")
                and index > 0
                and lines[index - 1].strip().startswith("@pytest.fixture")
            )
            if decorated:
                continue
        if path in MOCK_TESTS and message in (
            "unused attribute 'return_value'",
            "unused attribute 'side_effect'",
        ):
            attribute = message.split("'")[1]
            if f".{attribute}" in source and "=" in source:
                continue
        unknown.append(finding)
    return unknown


def classify_bandit(code: int, output: str) -> list[str]:
    unknown = []
    if code not in (0, 1):
        unknown.append(f"exit code {code}")
    findings = output.split(">> Issue: ")[1:]
    for finding in findings:
        issue = re.match(r"\[(B\d+):", finding)
        location = re.search(r"Location: (tests/[^:\n]+):(\d+):\d+", finding)
        if issue is None or location is None:
            unknown.append(finding.splitlines()[0])
            continue
        rule = issue.group(1)
        path, number = location.groups()
        source = line_at(path, number)
        fixture = path == SYSTEM_TEST
        if path in ALL_TESTS and rule == "B101" and source.startswith("assert "):
            continue
        if path in MOCK_TESTS and rule == "B105" and "password" in source:
            if re.search(r"['\"](?:somePassword|wrongPassword)['\"]", source):
                continue
        if fixture and rule == "B311" and "randint(" in source:
            continue
        if fixture and rule == "B404" and "subprocess" in source:
            continue
        if fixture and rule == "B603" and "Popen(" in source:
            continue
        unknown.append(f"{rule} at {path}:{number}")
    if code == 1 and not findings:
        unknown.append("analyzer failed without findings")
    return unknown


def main() -> int:
    vulture_code, vulture_output = run("8. Vulture tests", ["vulture", "tests"])
    bandit_code, bandit_output = run("9. Bandit tests", ["bandit", "-r", "tests"])
    unknown = classify_vulture(vulture_code, vulture_output)
    unknown += classify_bandit(bandit_code, bandit_output)
    report = Path("reports/factual.md")
    with report.open("a", encoding="utf-8") as stream:
        stream.write("## Test findings classification\n\n")
        if unknown:
            for finding in unknown:
                stream.write(f"- Unclassified: `{finding}`\n")
        else:
            stream.write("Unclassified findings: 0.\n")
        stream.write("\n")
    if unknown:
        for finding in unknown:
            print(f"Unclassified: {finding}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
