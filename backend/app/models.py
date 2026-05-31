from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IssueCategory(str, Enum):
    SECURITY = "security"
    PERFORMANCE = "performance"
    LOGIC_ERROR = "logic_error"
    CODE_STYLE = "code_style"
    TESTING = "testing"
    OPTIMIZATION = "optimization"
    OTHER = "other"


@dataclass
class PRInfo:
    owner: str
    repo: str
    number: int
    title: str = ""
    description: str = ""
    author: str = ""
    base_branch: str = ""
    head_branch: str = ""
    state: str = ""
    url: str = ""
    additions: int = 0
    deletions: int = 0
    changed_files: int = 0


@dataclass
class FileDiff:
    filename: str
    status: str
    patch: str = ""
    additions: int = 0
    deletions: int = 0
    previous_filename: Optional[str] = None


@dataclass
class ReviewIssue:
    file: str
    line_start: int = 0
    line_end: int = 0
    severity: Severity = Severity.MEDIUM
    category: IssueCategory = IssueCategory.OTHER
    title: str = ""
    description: str = ""
    suggestion: str = ""
    code_snippet: str = ""
    source: str = "static"
    optimized_code: Optional[str] = None
    extra_fields: dict = field(default_factory=dict)


@dataclass
class FileAnalysis:
    filename: str
    summary: str = ""
    issues: list[ReviewIssue] = field(default_factory=list)
    risk_score: float = 0.0
