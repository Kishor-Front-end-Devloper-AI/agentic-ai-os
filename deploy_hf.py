"""Automated Hugging Face Spaces deployment & runtime polling helper for AOS."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from huggingface_hub import HfApi

ROOT_DIR = Path(__file__).resolve().parent


def deploy() -> int:
    load_dotenv(ROOT_DIR / ".env")
    api = HfApi()
    user = api.whoami()["name"]
    space_id = os.getenv("HF_SPACE_ID") or f"{user}/agentic-ai-os"

    print(f"Ensuring Hugging Face Docker/Streamlit Space: {space_id}")
    api.create_repo(
        repo_id=space_id,
        repo_type="space",
        space_sdk="docker",
        private=False,
        exist_ok=True,
    )

    gemini_key = os.getenv("GEMINI_API_KEY", "")
    wake_word = os.getenv("AOS_WAKE_WORD", "Hey rama")
    if gemini_key:
        api.add_space_secret(repo_id=space_id, key="GEMINI_API_KEY", value=gemini_key)
    api.add_space_secret(repo_id=space_id, key="AOS_WAKE_WORD", value=wake_word)

    api.upload_folder(
        folder_path=str(ROOT_DIR),
        repo_id=space_id,
        repo_type="space",
        ignore_patterns=[
            ".env",
            ".env.*",
            ".git",
            ".git/*",
            "*.db",
            "__pycache__",
            "**/__pycache__/**",
            ".pytest_cache",
            ".pytest_cache/**",
            "workspace/*",
            "!workspace/.gitkeep",
        ],
    )

    for _ in range(40):
        runtime = api.get_space_runtime(repo_id=space_id)
        stage = getattr(runtime, "stage", str(runtime))
        print(f"Space runtime stage: {stage}")
        if stage == "RUNNING":
            print(f"Live Space URL: https://huggingface.co/spaces/{space_id}")
            return 0
        if stage in {"BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR"}:
            print(f"Deployment entered error stage: {stage}", file=sys.stderr)
            return 1
        time.sleep(10)

    print("Timed out waiting for Space to reach RUNNING.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(deploy())
