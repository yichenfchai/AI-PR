import re
from app.models import ReviewIssue, Severity, IssueCategory, FileDiff


class Rule:
    def __init__(self, rid, category, severity, title, desc, suggestion, pattern, file_filter=".*"):
        self.id = rid
        self.category = category
        self.severity = severity
        self.title = title
        self.description = desc
        self.suggestion = suggestion
        self.pattern = re.compile(pattern, re.MULTILINE)
        self.file_filter = re.compile(file_filter)


RULES = [
    Rule("SEC-001", IssueCategory.SECURITY, Severity.CRITICAL,
         "Hardcoded Credentials", "Code contains hardcoded secrets, passwords, or API keys.",
         "Use environment variables or a secrets manager (GitHub Secrets, Vault).",
         r'''(?i)(secret_key|api_key|password|token|access_key|private_key|auth_token)\s*[:=]\s*["'][\w\-\.]{8,}["']'''),
    Rule("SEC-002", IssueCategory.SECURITY, Severity.HIGH,
         "SQL Injection Risk", "String concatenation used to build SQL queries.",
         "Use parameterized queries (PreparedStatement) or ORM safe methods.",
         r'''(?i)(f["']\s*SELECT|f["']\s*INSERT|f["']\s*UPDATE|f["']\s*DELETE|\+\s*["']\s*SELECT|%\s*["']\s*SELECT)'''),
    Rule("SEC-003", IssueCategory.SECURITY, Severity.HIGH,
         "Command Injection Risk", "User input used in system command construction.",
         "Use subprocess.run with list arguments; validate input with whitelists.",
         r'''(os\.system|subprocess\.call|subprocess\.Popen|eval|exec)\s*\((?!"|'|\s)'''),
    Rule("SEC-004", IssueCategory.SECURITY, Severity.MEDIUM,
         "Insecure Deserialization", "pickle/yaml.load used on untrusted data.",
         "Use json.loads or yaml.safe_load instead.",
         r'''(pickle\.loads?|yaml\.load\s*\(|marshal\.loads?)'''),
    Rule("SEC-005", IssueCategory.SECURITY, Severity.MEDIUM,
         "Debug Mode Enabled", "DEBUG=True may expose sensitive data in production.",
         "Control DEBUG via environment variable; disable in production.",
         r'''(?i)(DEBUG\s*[:=]\s*True|debug\s*[:=]\s*true|ENV\s*[:=]\s*["']development["'])'''),
    Rule("PERF-001", IssueCategory.PERFORMANCE, Severity.HIGH,
         "N+1 Query Pattern", "Database query detected inside a loop.",
         "Use batch queries, eager loading (select_related/prefetch_related), or index maps.",
         r'''for\s+\w+\s+in\s.+:\s*\n\s*.*(\.all\(\)|\.filter\(|\.get\(|\.execute\(|\.query\()'''),
    Rule("PERF-002", IssueCategory.PERFORMANCE, Severity.MEDIUM,
         "Blocking I/O in Async", "Synchronous blocking call in async function.",
         "Replace with async equivalents: time.sleep -> asyncio.sleep, requests -> aiohttp/httpx.",
         r'''(?m)^\s*async def.*\n(?:\s*#.*\n)*\s*.*(time\.sleep|requests\.(get|post|put|delete)\()'''),
    Rule("LOGIC-001", IssueCategory.LOGIC_ERROR, Severity.HIGH,
         "Bare Except Clause", "Empty or bare except: swallows errors silently.",
         "Catch specific exception types; at minimum log the error.",
         r'''(?m)^\s*except\s*:\s*$'''),
    Rule("LOGIC-002", IssueCategory.LOGIC_ERROR, Severity.MEDIUM,
         "Mutable Default Argument", "Mutable default (list/dict/set) shared across calls.",
         "Use None as default and initialize inside: if x is None: x = []",
         r'''def\s+\w+\([^)]*=\s*(\[\s*\]|\{\s*\}|set\s*\(\s*\))\s*[,)]'''),
    Rule("LOGIC-003", IssueCategory.LOGIC_ERROR, Severity.LOW,
         "TODO/FIXME Leftover", "Incomplete work marker found.",
         "Resolve or create tracking issue for this TODO/FIXME.", r'''(?i)(#|//|/\*)\s*(TODO|FIXME|HACK|XXX)\b'''),
]


def run_static_analysis(diffs: list[FileDiff]) -> list[ReviewIssue]:
    issues = []
    for diff in diffs:
        if not diff.patch:
            continue
        for rule in RULES:
            if not rule.file_filter.search(diff.filename):
                continue
            for m in rule.pattern.finditer(diff.patch):
                line_num = max(1, diff.patch[:m.start()].count("\n"))
                issues.append(ReviewIssue(
                    file=diff.filename, line_start=line_num, line_end=line_num,
                    severity=rule.severity, category=rule.category,
                    title=rule.title, description=rule.description,
                    suggestion=rule.suggestion, code_snippet=m.group(0)[:200],
                    source="static",
                ))
    return issues


def check_test_coverage(diffs: list[FileDiff]) -> list[ReviewIssue]:
    src_files = [d for d in diffs if _is_src(d.filename) and d.status != "removed"]
    test_files = [d for d in diffs if _is_test(d.filename)]
    if not src_files:
        return []

    def extract_module(fn):
        base = re.sub(r"\.(py|js|ts|java|go|rs|rb|php)$", "", fn)
        base = base.replace("/", ".").replace("\\", ".")
        return re.sub(r"^tests?\.", "", base)

    src_mods = {extract_module(f.filename) for f in src_files}
    test_mods = {extract_module(f.filename) for f in test_files}
    uncovered = src_mods - test_mods

    if len(uncovered) > len(src_mods) * 0.3:
        return [ReviewIssue(
            file="", severity=Severity.MEDIUM, category=IssueCategory.TESTING,
            title="Test Coverage Gap",
            description=f"{len(src_mods)} source modules changed, only {len(test_mods)} have test changes. Missing: {', '.join(sorted(uncovered)[:10])}",
            suggestion="Add tests for critical paths, edge cases, and error handling.",
            source="static",
        )]
    return []


def _is_src(fn: str) -> bool:
    for p in [r"test", r"__pycache__", r"\.test\.", r"^tests?/"]:
        if re.search(p, fn):
            return False
    return bool(re.search(r"\.(py|js|ts|java|go|rs|rb|php|c|cpp|h|hpp)$", fn))


def _is_test(fn: str) -> bool:
    return bool(re.search(r"(test_|_test\.|spec\.|^tests?/)", fn))
