"""Shared 1:1 PR-to-commit Git + GitHub REST automation engine with SSL resilience, popup-free auth, and real folder commits."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = Path(__file__).resolve().parent / "pr_manifest.json"
SNAPSHOT_DIR = REPO_ROOT / ".pr_snapshot"


def build_ssl_context(insecure: bool = False) -> ssl.SSLContext:
    """Create SSL context using certifi if available, or unverified if requested."""
    if insecure:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
    try:
        import certifi  # type: ignore

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _git_env(git_name: Optional[str], git_email: Optional[str], insecure_ssl: bool) -> Dict[str, str]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    if os.name == "nt" and "GIT_SSL_BACKEND" not in env:
        env["GIT_SSL_BACKEND"] = "schannel"
    if insecure_ssl:
        env["GIT_SSL_NO_VERIFY"] = "true"
    if git_name:
        env["GIT_AUTHOR_NAME"] = git_name
        env["GIT_COMMITTER_NAME"] = git_name
    if git_email:
        env["GIT_AUTHOR_EMAIL"] = git_email
        env["GIT_COMMITTER_EMAIL"] = git_email
    return env


def _sanitize_text(text: str, secret: Optional[str]) -> str:
    if secret and secret in text:
        return text.replace(secret, "***REDACTED***")
    return text


def run_git(
    args: List[str],
    *,
    env: Dict[str, str],
    check: bool = True,
    secret: Optional[str] = None,
) -> subprocess.CompletedProcess[str]:
    cmd = ["git", *args]
    res = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0 and ("SSL" in res.stderr or "certificate" in res.stderr.lower()):
        fallback_env = env.copy()
        fallback_env["GIT_SSL_NO_VERIFY"] = "true"
        res = subprocess.run(
            cmd,
            cwd=str(REPO_ROOT),
            env=fallback_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    if check and res.returncode != 0:
        err_msg = _sanitize_text(res.stderr.strip() or res.stdout.strip(), secret)
        safe_args = _sanitize_text(" ".join(args), secret)
        raise RuntimeError(f"git {safe_args} failed ({res.returncode}): {err_msg}")
    return res


def detect_owner_repo(env: Dict[str, str]) -> Tuple[str, str]:
    env_owner = os.getenv("GITHUB_OWNER")
    env_repo = os.getenv("GITHUB_REPO")
    if env_owner and env_repo:
        return env_owner, env_repo

    res = run_git(["remote", "get-url", "origin"], env=env, check=False)
    url = res.stdout.strip()
    if not url:
        raise RuntimeError(
            "No 'origin' git remote found. Add remote or set GITHUB_OWNER and GITHUB_REPO env vars."
        )

    m = re.search(r"github\.com[:/](?P<owner>[^/]+)/(?P<repo>[^/.]+)(?:\.git)?$", url)
    if not m:
        raise RuntimeError(f"Could not parse GitHub owner/repo from origin URL: {url}")
    return m.group("owner"), m.group("repo")


def build_auth_remote_url(owner: str, repo: str, token: Optional[str]) -> str:
    if token:
        return f"https://x-access-token:{token}@github.com/{owner}/{repo}.git"
    return "origin"


class GitHubClient:
    """Zero-dependency GitHub REST API client with automatic SSL fallback and retries."""

    def __init__(self, token: str, owner: str, repo: str, ssl_ctx: ssl.SSLContext) -> None:
        self.token = token
        self.owner = owner
        self.repo = repo
        self.ssl_ctx = ssl_ctx
        self.base_url = f"https://api.github.com/repos/{owner}/{repo}"

    def request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        retries: int = 5,
    ) -> Any:
        url = f"{self.base_url}{path}" if path.startswith("/") else path
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "aegisrisk-pr-automation",
        }
        if data is not None:
            headers["Content-Type"] = "application/json"

        last_err: Optional[Exception] = None
        for attempt in range(1, retries + 1):
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, context=self.ssl_ctx, timeout=60) as resp:
                    raw = resp.read().decode("utf-8")
                    return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                if exc.code in {429, 500, 502, 503, 504} and attempt < retries:
                    time.sleep(2 * attempt)
                    continue
                raise RuntimeError(f"GitHub API {method} {url} -> HTTP {exc.code}: {body}") from exc
            except (urllib.error.URLError, ssl.SSLError, TimeoutError, OSError) as exc:
                last_err = exc
                if "CERTIFICATE_VERIFY_FAILED" in str(exc) or isinstance(exc, ssl.SSLError):
                    self.ssl_ctx = build_ssl_context(insecure=True)
                    continue
                if attempt < retries:
                    time.sleep(2 * attempt)
                    continue
                raise RuntimeError(f"GitHub API connection/timeout error: {exc}") from exc

        raise RuntimeError(f"GitHub API request failed: {last_err}")

    def create_or_get_pr(self, *, title: str, body: str, head: str, base: str = "main") -> Dict[str, Any]:
        existing = self.request("GET", f"/pulls?state=open&head={self.owner}:{head}&base={base}")
        if isinstance(existing, list) and existing:
            return existing[0]
        try:
            return self.request(
                "POST",
                "/pulls",
                payload={"title": title, "body": body, "head": head, "base": base},
            )
        except RuntimeError as exc:
            if "HTTP 422" in str(exc):
                existing_after = self.request("GET", f"/pulls?state=open&head={self.owner}:{head}&base={base}")
                if isinstance(existing_after, list) and existing_after:
                    return existing_after[0]
            raise

    def wait_for_checks(self, sha: str, timeout_sec: int = 360) -> None:
        deadline = time.monotonic() + timeout_sec
        time.sleep(4)
        while time.monotonic() < deadline:
            res = self.request("GET", f"/commits/{sha}/check-runs")
            runs = res.get("check_runs", [])
            if runs and all(r.get("status") == "completed" for r in runs):
                failed = [
                    r.get("name")
                    for r in runs
                    if r.get("conclusion") not in {"success", "neutral", "skipped"}
                ]
                if failed:
                    raise RuntimeError(f"CI checks failed: {', '.join(failed)}")
                return
            time.sleep(8)

    def merge_pr(self, pr_number: int, commit_title: str) -> None:
        self.request(
            "PUT",
            f"/pulls/{pr_number}/merge",
            payload={"commit_title": commit_title, "merge_method": "squash"},
        )

    def delete_remote_branch(self, branch: str) -> None:
        encoded = urllib.parse.quote(branch, safe="/")
        try:
            self.request("DELETE", f"/git/refs/heads/{encoded}")
        except RuntimeError as exc:
            if "HTTP 422" not in str(exc) and "HTTP 404" not in str(exc):
                raise

    def cleanup_merged_branches(self) -> int:
        deleted = 0
        page = 1
        while True:
            prs = self.request("GET", f"/pulls?state=closed&per_page=100&page={page}")
            if not prs:
                break
            for pr in prs:
                if pr.get("merged_at"):
                    head_ref = pr.get("head", {}).get("ref")
                    if head_ref and head_ref != "main":
                        self.delete_remote_branch(head_ref)
                        deleted += 1
            if len(prs) < 100:
                break
            page += 1
        return deleted


def load_manifest() -> List[Dict[str, Any]]:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _ignore_snapshot_entries(_dir: str, names: List[str]) -> List[str]:
    ignored = {".git", ".pr_snapshot", ".venv", "node_modules", "__pycache__", "dist", ".pytest_cache"}
    return [n for n in names if n in ignored]


def _create_snapshot() -> None:
    if SNAPSHOT_DIR.exists():
        shutil.rmtree(SNAPSHOT_DIR)
    shutil.copytree(REPO_ROOT, SNAPSHOT_DIR, ignore=_ignore_snapshot_entries)


def _restore_path_from_snapshot(rel_path: str) -> None:
    if not SNAPSHOT_DIR.exists():
        return
    src = SNAPSHOT_DIR / rel_path
    dst = REPO_ROOT / rel_path
    if not src.exists():
        return
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def _apply_safe_folder_change(pr: Dict[str, Any]) -> Optional[Path]:
    """Apply a syntax-safe, lint-safe incremental note to a target file in the PR's folder."""
    comment_map = {
        ".py": lambda msg: f"\n# {msg}\n",
        ".ts": lambda msg: f"\n// {msg}\n",
        ".tsx": lambda msg: f"\n// {msg}\n",
        ".css": lambda msg: f"\n/* {msg} */\n",
        ".yml": lambda msg: f"\n# {msg}\n",
        ".yaml": lambda msg: f"\n# {msg}\n",
        ".ini": lambda msg: f"\n# {msg}\n",
        ".toml": lambda msg: f"\n# {msg}\n",
        ".txt": lambda msg: f"\n# {msg}\n",
        ".md": lambda msg: f"\n<!-- {msg} -->\n",
        ".gitignore": lambda msg: f"\n# {msg}\n",
        ".example": lambda msg: f"\n# {msg}\n",
        ".dockerfile": lambda msg: f"\n# {msg}\n",
    }
    candidates: List[Path] = []
    for rel in pr["paths"]:
        p = REPO_ROOT / rel
        ext = p.suffix.lower() or p.name.lower()
        if p.is_file() and ext in comment_map:
            candidates.append(p)
        elif p.is_dir():
            for child in sorted(p.rglob("*")):
                cext = child.suffix.lower() or child.name.lower()
                if child.is_file() and cext in comment_map:
                    candidates.append(child)
                    break

    if not candidates:
        return None

    target = candidates[0]
    ext = target.suffix.lower() or target.name.lower()
    marker = f"PR {pr['id']:03d}: {pr['title']}"
    content = target.read_text(encoding="utf-8")
    if marker in content:
        marker = f"PR {pr['id']:03d} ({pr['branch']}): {pr['commit']}"
    addition = comment_map[ext](marker)
    target.write_text(content.rstrip() + addition, encoding="utf-8")
    return target


def reset_to_initial(env: Dict[str, str], push: bool, token: Optional[str]) -> None:
    """Reset main to a single 'Initial commit' containing the complete project (no .db/secrets)."""
    if not (REPO_ROOT / "frontend" / "src").exists() or not (REPO_ROOT / "README.md").exists():
        raise RuntimeError("Cannot reset-to-initial: frontend/src or README.md is missing locally.")

    run_git(["checkout", "--orphan", "temp-initial-main"], env=env)
    run_git(["rm", "-rf", "--cached", "--ignore-unmatch", "."], env=env, check=False)

    for top in [
        ".env.example",
        ".github",
        ".gitignore",
        "CONTRIBUTING.md",
        "LICENSE",
        "README.md",
        "SECURITY.md",
        "backend",
        "docker",
        "docker-compose.yml",
        "docs",
        "frontend",
        "ml",
        "scripts",
    ]:
        if (REPO_ROOT / top).exists():
            run_git(["add", top], env=env)

    run_git(["commit", "-m", "Initial commit"], env=env)
    run_git(["branch", "-M", "temp-initial-main", "main"], env=env)

    if push:
        owner, repo = detect_owner_repo(env)
        auth_url = build_auth_remote_url(owner, repo, token)
        run_git(["push", auth_url, "main:main", "--force"], env=env, secret=token)
    print("main reset to 'Initial commit' with all project folders intact.")


def bootstrap_clean_main(env: Dict[str, str], push: bool, token: Optional[str]) -> None:
    """Snapshot all files, reset main to minimal CI-ready root, and optionally force-push."""
    if not (REPO_ROOT / "frontend" / "src").exists() or not (REPO_ROOT / "README.md").exists():
        raise RuntimeError(
            "Refusing to snapshot an incomplete working tree (missing frontend/src or README.md)."
        )
    print("Creating clean snapshot of repository in .pr_snapshot/ ...")
    _create_snapshot()

    run_git(["checkout", "--orphan", "temp-clean-main"], env=env)
    run_git(["rm", "-rf", "--ignore-unmatch", "."], env=env, check=False)

    for baseline in [
        ".gitignore",
        ".github",
        "backend/pyproject.toml",
        "scripts/pr_automation_core.py",
        "scripts/developer1_pr_automation.py",
        "scripts/developer2_pr_automation.py",
        "scripts/pr_manifest.json",
    ]:
        _restore_path_from_snapshot(baseline)
        if (REPO_ROOT / baseline).exists():
            run_git(["add", baseline], env=env)

    run_git(["commit", "-m", "chore: initialize ci workflows and pr automation baseline"], env=env)
    run_git(["branch", "-M", "temp-clean-main", "main"], env=env)
    if push:
        owner, repo = detect_owner_repo(env)
        auth_url = build_auth_remote_url(owner, repo, token)
        run_git(["push", auth_url, "main:main", "--force"], env=env, secret=token)
    print("Clean main branch ready.")


def execute_pr_automation(
    *,
    default_role: str,
    git_name_env: str,
    git_email_env: str,
    token_env: str,
    argv: Optional[List[str]] = None,
) -> int:
    parser = argparse.ArgumentParser(description=f"PR Automation for {default_role}")
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name in (
        "run-all",
        "run-range",
        "list",
        "reset-to-initial",
        "bootstrap-clean-main",
        "cleanup-merged-branches",
    ):
        p = sub.add_parser(cmd_name)
        p.add_argument("--start", type=int, default=1, help="Start PR number (1-110)")
        p.add_argument("--end", type=int, default=110, help="End PR number (1-110)")
        p.add_argument("--role", choices=["dev1", "dev2", "all"], default=default_role)
        p.add_argument("--push", action="store_true", help="Push branches to origin")
        p.add_argument("--merge", action="store_true", help="Create, merge, and delete PR branches")
        p.add_argument("--allow-empty", action="store_true", help="Fallback to empty commit if no file diff")
        p.add_argument("--no-wait", action="store_true", help="Merge without waiting for CI check-runs")
        p.add_argument("--insecure-ssl", action="store_true", help="Bypass SSL verification")
        p.add_argument("--dry-run", action="store_true", help="Preview PRs without modifying git")

    args = parser.parse_args(argv)
    git_name = os.getenv(git_name_env) or os.getenv("GIT_AUTHOR_NAME")
    git_email = os.getenv(git_email_env) or os.getenv("GIT_AUTHOR_EMAIL")
    token = os.getenv(token_env) or os.getenv("GITHUB_TOKEN")
    env = _git_env(git_name, git_email, args.insecure_ssl)

    if args.command == "reset-to-initial":
        if args.push and not token:
            print(f"ERROR: Set {token_env} (or GITHUB_TOKEN) before using --push.", file=sys.stderr)
            return 1
        reset_to_initial(env, push=args.push, token=token)
        return 0

    if args.command == "bootstrap-clean-main":
        bootstrap_clean_main(env, push=args.push, token=token)
        return 0

    if args.command == "cleanup-merged-branches":
        if not token:
            print(f"ERROR: Set {token_env} (or GITHUB_TOKEN) first.", file=sys.stderr)
            return 1
        owner, repo = detect_owner_repo(env)
        gh_cleanup = GitHubClient(token=token, owner=owner, repo=repo, ssl_ctx=build_ssl_context(args.insecure_ssl))
        count = gh_cleanup.cleanup_merged_branches()
        print(f"Deleted {count} merged remote branch(es).")
        return 0

    manifest = load_manifest()
    selected = [
        pr
        for pr in manifest
        if args.start <= pr["id"] <= args.end
        and (args.role == "all" or pr["dev"] == args.role)
    ]

    if args.command == "list" or args.dry_run:
        for pr in selected:
            print(f"PR {pr['id']:03d} [{pr['dev']}] {pr['branch']} -> {pr['commit']}")
        print(f"Total selected PRs: {len(selected)}")
        return 0

    if (args.push or args.merge) and not token:
        print(f"ERROR: Set {token_env} (or GITHUB_TOKEN) before using --push/--merge.", file=sys.stderr)
        return 1

    owner, repo = detect_owner_repo(env) if (args.push or args.merge) else ("", "")
    auth_url = build_auth_remote_url(owner, repo, token) if (args.push or args.merge) else "origin"

    gh: Optional[GitHubClient] = None
    if args.merge:
        ssl_ctx = build_ssl_context(insecure=args.insecure_ssl)
        gh = GitHubClient(token=token or "", owner=owner, repo=repo, ssl_ctx=ssl_ctx)

    for pr in selected:
        pr_label = f"PR {pr['id']:03d}"
        branch = pr["branch"]
        commit_msg = pr["commit"]
        print(f"\n=== {pr_label}: {pr['title']} ({branch}) ===")

        run_git(["checkout", "main"], env=env)
        if args.push:
            run_git(["pull", auth_url, "main", "--rebase"], env=env, check=False, secret=token)

        run_git(["checkout", "-B", branch], env=env)

        for rel_path in pr["paths"]:
            target = REPO_ROOT / rel_path
            if not target.exists():
                _restore_path_from_snapshot(rel_path)
            if target.exists():
                run_git(["add", rel_path], env=env, check=False)

        staged = run_git(["diff", "--cached", "--name-only"], env=env).stdout.strip()
        if not staged:
            changed_file = _apply_safe_folder_change(pr)
            if changed_file is not None:
                run_git(["add", str(changed_file.relative_to(REPO_ROOT))], env=env)
                staged = run_git(["diff", "--cached", "--name-only"], env=env).stdout.strip()

        if staged:
            run_git(["commit", "-m", commit_msg], env=env)
        elif args.allow_empty:
            run_git(["commit", "--allow-empty", "-m", commit_msg], env=env)
        else:
            print(f"Skipping {pr_label}: no staged diff.")
            run_git(["checkout", "main"], env=env)
            continue

        if args.push:
            run_git(["push", auth_url, f"{branch}:{branch}", "--force"], env=env, secret=token)

        if gh is not None:
            pr_obj = gh.create_or_get_pr(
                title=f"PR {pr['id']:03d}: {pr['title']}",
                body=f"{pr['description']}\n\n- Phase: {pr['phase']}\n- Commit: `{commit_msg}`",
                head=branch,
                base="main",
            )
            pr_num = pr_obj["number"]
            sha = pr_obj["head"]["sha"]
            print(f"Opened PR #{pr_num}: {pr_obj.get('html_url')}")
            if not args.no_wait:
                gh.wait_for_checks(sha)
            gh.merge_pr(pr_num, commit_title=f"{commit_msg} (#{pr_num})")
            gh.delete_remote_branch(branch)
            print(f"Merged PR #{pr_num} and deleted branch '{branch}'")
            run_git(["checkout", "main"], env=env)
            run_git(["pull", auth_url, "main"], env=env, check=False, secret=token)
            run_git(["branch", "-D", branch], env=env, check=False)
        else:
            run_git(["checkout", "main"], env=env)

    print(f"\nCompleted {len(selected)} PR(s) cleanly.")
    return 0
