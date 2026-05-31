import json
import re
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import AsyncGenerator

from app.models import PRInfo, FileDiff, ReviewIssue, FileAnalysis, Severity, IssueCategory
from app.services.github_client import GitHubClient
from app.services.ai_client import AIClient
from app.skills.registry import SkillDefinition
from app.static_rules import run_static_analysis, check_test_coverage


async def run_pipeline(
    gh: GitHubClient,
    ai: AIClient,
    skill: SkillDefinition,
    owner: str, repo: str, pr_number: int,
) -> AsyncGenerator[dict, None]:
    """Main pipeline: yields SSE event dicts progressively."""

    # ---- Stage 0: Fetch PR ----
    yield {"event": "progress", "data": {"stage": "fetch", "message": "Fetching PR data from GitHub...", "percent": 5}}
    loop = asyncio.get_running_loop()

    def _fetch():
        info = gh.get_pr_info(owner, repo, pr_number)
        diffs = gh.get_pr_diff(owner, repo, pr_number)
        return info, diffs

    pr_info, diffs = await loop.run_in_executor(None, _fetch)

    if not diffs:
        yield {"event": "error", "data": {"message": "No file changes found in PR."}}
        return

    yield {"event": "progress", "data": {"stage": "fetch", "message": f"Fetched {len(diffs)} changed files.", "percent": 10}}
    yield {"event": "pr_info", "data": _serialize_pr(pr_info)}

    # ---- Stage 1: Static Rules ----
    if skill.id != "code_optimize":
        yield {"event": "progress", "data": {"stage": "static", "message": "Running static rule engine...", "percent": 15}}
        static_issues = await loop.run_in_executor(None, lambda: (
            run_static_analysis(diffs) + check_test_coverage(diffs)
        ))
        for issue in static_issues:
            yield {"event": "issue", "data": _serialize_issue(issue)}
        yield {"event": "progress", "data": {"stage": "static", "message": f"Static scan: {len(static_issues)} issues found.", "percent": 20}}
    else:
        yield {"event": "progress", "data": {"stage": "static", "message": "Skipping static rules for optimization mode.", "percent": 20}}

    # ---- Stage 2: AI Summary ----
    yield {"event": "progress", "data": {"stage": "summary", "message": "Generating AI change summary...", "percent": 25}}

    summary_prompt = _build_summary_prompt(skill.prompt_summary, pr_info, diffs)
    summary_text = await loop.run_in_executor(None, lambda: ai.chat(skill.prompt_summary, summary_prompt, json_mode=True))
    summary_data = _safe_json(summary_text)
    yield {"event": "progress", "data": {"stage": "summary", "message": "Summary complete.", "percent": 30}}
    if summary_data:
        yield {"event": "summary", "data": summary_data}

    # ---- Stage 3: Per-File AI Analysis ----
    analysis_targets = [d for d in diffs if d.status != "removed" and d.patch and _should_analyze(d.filename)]
    total_files = len(analysis_targets)
    yield {"event": "progress", "data": {"stage": "analysis", "message": f"Analyzing {total_files} files with AI...", "percent": 35}}

    all_issues: list[ReviewIssue] = []
    file_analyses: list[dict] = []
    executor = ThreadPoolExecutor(max_workers=3)

    def analyze_file(diff: FileDiff):
        patch = _truncate(diff.patch, 6000)
        user_prompt = f"""PR title: {pr_info.title}
PR description: {pr_info.description or '(none)'}
File: {diff.filename}  Status: {diff.status}  Changes: +{diff.additions}/-{diff.deletions}

```diff
{patch}
```"""
        text = ai.chat(skill.prompt_file_analysis, user_prompt, json_mode=True)
        return diff, _safe_json(text)

    tasks = []
    for d in analysis_targets:
        tasks.append(loop.run_in_executor(executor, analyze_file, d))

    completed = 0
    for coro in asyncio.as_completed(tasks):
        try:
            diff, data = await coro
            completed += 1
            pct = 35 + int(45 * completed / total_files)
            yield {"event": "progress", "data": {"stage": "analysis", "message": f"Analyzed {diff.filename} ({completed}/{total_files})", "percent": pct}}

            issues = []
            for item in data.get("issues", []) if data else []:
                issue = ReviewIssue(
                    file=diff.filename,
                    severity=Severity(item.get("severity", "medium")),
                    category=IssueCategory(item.get("category", "other")),
                    title=item.get("title", ""),
                    description=item.get("description", ""),
                    suggestion=item.get("suggestion", ""),
                    code_snippet=item.get("code_snippet", "")[:300],
                    optimized_code=item.get("optimized_code"),
                    source="ai",
                    extra_fields={k: v for k, v in item.items() if k not in (
                        "severity", "category", "title", "description",
                        "suggestion", "code_snippet", "optimized_code"
                    )},
                )
                issues.append(issue)
                all_issues.append(issue)
                yield {"event": "issue", "data": _serialize_issue(issue)}

            file_analyses.append({
                "filename": diff.filename,
                "summary": data.get("summary", "") if data else "",
                "risk_score": float(data.get("risk_score", 0)) if data else 0,
                "issues": [{"severity": i.severity.value, "title": i.title} for i in issues],
            })
        except Exception as e:
            completed += 1
            yield {"event": "progress", "data": {"stage": "analysis", "message": f"Error analyzing {diff.filename}: {e}", "percent": 35 + int(45 * completed / total_files)}}

    executor.shutdown(wait=False)

    # ---- Stage 4: Overall Assessment ----
    yield {"event": "progress", "data": {"stage": "overall", "message": "Generating overall assessment...", "percent": 85}}

    overall_prompt = _build_overall_prompt(pr_info, file_analyses, all_issues)
    overall_text = await loop.run_in_executor(None, lambda: ai.chat(skill.prompt_overall, overall_prompt, json_mode=True))
    overall_data = _safe_json(overall_text)

    yield {"event": "progress", "data": {"stage": "overall", "message": "Assessment complete.", "percent": 95}}

    if overall_data:
        yield {"event": "overall", "data": overall_data}

    # ---- Complete ----
    stats = {
        "total_files": len(diffs),
        "analyzed_files": len(analysis_targets),
        "total_issues": len(all_issues),
        "static_issues": sum(1 for i in all_issues if i.source == "static"),
        "ai_issues": sum(1 for i in all_issues if i.source == "ai"),
    }
    yield {"event": "complete", "data": stats}


# ---- Helpers ----

def _build_summary_prompt(template: str, pr_info: PRInfo, diffs: list[FileDiff]) -> str:
    filenames = "、".join(d.filename for d in diffs[:30])
    if len(diffs) > 30:
        filenames += f" ... ({len(diffs)} files total)"
    return f"""PR: {pr_info.title}
Branch: {pr_info.head_branch} -> {pr_info.base_branch}
Description: {pr_info.description or '(none)'}
Stats: {pr_info.changed_files} files, +{pr_info.additions}/-{pr_info.deletions}
Files: {filenames}"""


def _build_overall_prompt(pr_info: PRInfo, file_analyses: list[dict], issues: list[ReviewIssue]) -> str:
    fa_lines = []
    for fa in file_analyses[:20]:
        issue_str = " | ".join(
            f"[{i['severity']}] {i['title']}" for i in fa.get("issues", [])[:3]
        )
        fa_lines.append(f"- {fa['filename']} (risk:{fa['risk_score']:.1f}) {issue_str}")

    static_issues = [i for i in issues if i.source == "static"][:10]
    static_str = "\n".join(
        f"- [{i.severity.value}] {i.file}:{i.line_start} - {i.title}"
        for i in static_issues
    )

    return f"""PR: {pr_info.title}

Per-file analysis results:
{chr(10).join(fa_lines) if fa_lines else '(none)'}

Static scan found:
{static_str if static_str else '(none)'}

Please produce the overall assessment."""


def _should_analyze(filename: str) -> bool:
    skip = [
        r"\.(lock|json|xml|yaml|yml|toml|cfg|ini)$",
        r"(package-lock|yarn\.lock|poetry\.lock|Cargo\.lock)$",
        r"\.(svg|png|jpg|jpeg|gif|ico|woff|woff2|ttf|eot)$",
        r"(migrations|snapshots)/", r"\.(min\.(js|css))$",
        r"dist/|build/|vendor/|node_modules/",
    ]
    for p in skip:
        if re.search(p, filename, re.IGNORECASE):
            return False
    return True


def _truncate(patch: str, max_tokens: int) -> str:
    max_chars = max_tokens * 4
    if len(patch) <= max_chars:
        return patch
    half = max_chars // 2
    return patch[:half] + "\n... (truncated) ...\n" + patch[-half:]


def _safe_json(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
    return {}


def _serialize_pr(pr: PRInfo) -> dict:
    return {
        "title": pr.title, "author": pr.author, "url": pr.url,
        "branch": f"{pr.head_branch} -> {pr.base_branch}",
        "stats": {"files": pr.changed_files, "additions": pr.additions, "deletions": pr.deletions},
    }


def _serialize_issue(issue: ReviewIssue) -> dict:
    d = {
        "file": issue.file, "line": issue.line_start,
        "severity": issue.severity.value, "category": issue.category.value,
        "title": issue.title, "description": issue.description,
        "suggestion": issue.suggestion, "codeSnippet": issue.code_snippet,
        "source": issue.source, "optimizedCode": issue.optimized_code,
    }
    d.update(issue.extra_fields)
    return d
