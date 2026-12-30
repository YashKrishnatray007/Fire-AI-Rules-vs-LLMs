"""Interactive, optional sample. No key written to disk."""

import os
import subprocess
import sys
from getpass import getpass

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
        env["GEMINI_API_KEY"] = getpass("Gemini key (input hidden): ").strip()
    if not env["GEMINI_API_KEY"]:
        sys.exit("No key entered. Nothing sent.")
    model = input("Free-tier model ID, or Enter for configured default: ").strip()
    if model:
        env["GEMINI_MODEL"] = model
    sys.exit(
        subprocess.call([sys.executable, "-B", "run.py", "--live", "sample"], env=env)
    )
