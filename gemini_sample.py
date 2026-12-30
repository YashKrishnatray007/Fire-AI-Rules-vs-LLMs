"""Interactive, optional sample. Optional Windows encryption outside the repository."""

import os
import subprocess
import sys
from getpass import getpass

from local_key import load_key, save_key

if __name__ == "__main__":
    print(
        "This optional step sends synthetic salary cases and public NYC 311 samples to Gemini."
    )
    print(
        "Use a free-tier key with billing disabled. Up to 17 requests, subject to quota."
    )
    if input("Type RUN to continue or press Enter to exit. ").strip() != "RUN":
        sys.exit()
    env = os.environ.copy()
    if not env.get("GEMINI_API_KEY"):
        env["GEMINI_API_KEY"] = load_key()
    if not env["GEMINI_API_KEY"]:
        env["GEMINI_API_KEY"] = getpass("Gemini key (input hidden): ").strip()
        if (
            env["GEMINI_API_KEY"]
            and os.name == "nt"
            and input(
                "Type SAVE to encrypt for this Windows user, or Enter for this session only: "
            ).strip()
            == "SAVE"
        ):
            save_key(env["GEMINI_API_KEY"])
    if not env["GEMINI_API_KEY"]:
        sys.exit("No key entered. Nothing sent.")
    model = input("Free-tier model ID, or Enter for configured default: ").strip()
    if model:
        env["GEMINI_MODEL"] = model
    sys.exit(
        subprocess.call([sys.executable, "-B", "run.py", "--live", "sample"], env=env)
    )
