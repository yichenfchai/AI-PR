import os
import re
import ssl
import httpx
from typing import Optional
from app.models import PRInfo, FileDiff


class GitHubClient:
    def __init__(self, token: str = "", timeout: int = 30):
        self.token = token
        self.timeout = timeout

        verify = os.getenv("SSL_VERIFY", "true").lower() not in ("false", "0", "no", "off")
        ca_bundle = os.getenv("REQUESTS_CA_BUNDLE") or os.getenv("SSL_CERT_FILE")

        client_kwargs = {
            "headers": {
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "ai-pr-review/2.0",
            },
            "timeout": timeout,
        }

        if not verify:
            client_kwargs["verify"] = False
        elif ca_bundle:
            client_kwargs["verify"] = ca_bundle

        self.client = httpx.Client(**client_kwargs)
        if token:
            self.client.headers["Authorization"] = f"Bearer {token}"

    def parse_pr_url(self, url: str) -> tuple[str, str, int]:
        m = re.search(r"github\.com/([^/]+)/([^/]+)/pull/(\d+)", url)
        if not m:
            raise ValueError(f"Cannot parse PR URL: {url}")
        return m.group(1), m.group(2), int(m.group(3))

    def get_pr_info(self, owner: str, repo: str, pr_number: int) -> PRInfo:
        url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"
        resp = self.client.get(url)
        resp.raise_for_status()
        data = resp.json()
        return PRInfo(
            owner=owner, repo=repo, number=pr_number,
            title=data.get("title", ""),
            description=data.get("body") or "",
            author=data.get("user", {}).get("login", ""),
            base_branch=data.get("base", {}).get("ref", ""),
            head_branch=data.get("head", {}).get("ref", ""),
            state=data.get("state", ""),
            url=data.get("html_url", ""),
            additions=data.get("additions", 0),
            deletions=data.get("deletions", 0),
            changed_files=data.get("changed_files", 0),
        )

    def get_pr_diff(self, owner: str, repo: str, pr_number: int,
                    max_files: int = 100) -> list[FileDiff]:
        url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files"
        all_files = []
        page = 1
        while True:
            resp = self.client.get(url, params={"per_page": 100, "page": page})
            resp.raise_for_status()
            page_data = resp.json()
            if not page_data:
                break
            all_files.extend(page_data)
            if len(all_files) >= max_files:
                all_files = all_files[:max_files]
                break
            page += 1
            if page > 10:
                break

        diffs = []
        for f in all_files:
            diffs.append(FileDiff(
                filename=f.get("filename", ""),
                status=f.get("status", "modified"),
                patch=f.get("patch", ""),
                additions=f.get("additions", 0),
                deletions=f.get("deletions", 0),
                previous_filename=f.get("previous_filename"),
            ))
        return diffs
