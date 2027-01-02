"""Developer 1 PR automation CLI (supports run-all, run-range, --start/--end, --push, --merge)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pr_automation_core import execute_pr_automation  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(
        execute_pr_automation(
            default_role="dev1",
            git_name_env="DEV1_GIT_NAME",
            git_email_env="DEV1_GIT_EMAIL",
            token_env="DEVELOPER_1_GITHUB_TOKEN",
        )
    )
