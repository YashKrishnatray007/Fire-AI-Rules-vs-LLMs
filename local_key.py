"""Optional Windows user-bound storage for the interactive launcher."""

import os
import subprocess
from pathlib import Path


def credential_path():
    return Path(os.environ["LOCALAPPDATA"]) / "FireAI-Yash" / "gemini.dpapi"


def protect(value, *, decrypt=False):
    # Only ciphertext or a key passes through stdin. No secrets in process arguments.
    action = (
        "$b=[Convert]::FromBase64String($value); "
        "$out=[Security.Cryptography.ProtectedData]::Unprotect($b,$null,'CurrentUser'); "
        "[Console]::Write([Text.Encoding]::UTF8.GetString($out))"
        if decrypt
        else "$b=[Text.Encoding]::UTF8.GetBytes($value); "
        "$out=[Security.Cryptography.ProtectedData]::Protect($b,$null,'CurrentUser'); "
        "[Console]::Write([Convert]::ToBase64String($out))"
    )
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "$ErrorActionPreference='Stop'; [void][Reflection.Assembly]::LoadWithPartialName('System.Security'); $value=[Console]::In.ReadToEnd(); "
            + action,
        ],
        input=value,
        text=True,
        capture_output=True,
        timeout=20,
    )
    if result.returncode or not result.stdout.strip():
        raise RuntimeError(
            "Windows key storage failed. Check the Windows user or use a session key."
        )
    return result.stdout.strip()


def load_key():
    if os.name != "nt" or not credential_path().is_file():
        return ""
    return protect(credential_path().read_text(encoding="ascii"), decrypt=True)


def save_key(key):
    if (
        os.name != "nt"
        or not key
        or not key.isascii()
        or not key.isprintable()
        or " " in key
    ):
        raise ValueError("Use a single API key on Windows.")
    path = credential_path()
    encrypted = protect(key)
    if protect(encrypted, decrypt=True) != key:
        raise RuntimeError("Could not verify the saved credential.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="ascii") as dest:
        dest.write(encrypted)
