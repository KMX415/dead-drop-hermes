"""Run the credential-free release scenarios from any working directory."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
node = shutil.which("node")
if not node:
    raise SystemExit("Install Node.js 22+ to run the bundled transport tests.")

with tempfile.TemporaryDirectory(prefix="dead-drop-release-") as home:
    env = dict(os.environ, HERMES_HOME=home, HERMES_MANAGED_DIR=str(Path(home)/"managed"),
               HERMES_ENABLE_PROJECT_PLUGINS="0", PYTHONDONTWRITEBYTECODE="1")
    for name in ("DEAD_DROP_GITHUB_TOKEN","GH_TOKEN","GITHUB_TOKEN","AGENT_MAILBOX_REPO"):
        env.pop(name,None)
    def run(label,args):
        print(f"\n{label}",flush=True)
        subprocess.run(args,cwd=root,env=env,check=True)

    run("Plugin workflows, setup, authorization and recovery",
        [sys.executable,"-m","unittest","discover","-s","tests","-v"])
    run("Bundled authentication and mailbox storage",
        [node,"--test",*map(str,sorted((root/"tests").glob("*.test.mjs")))])
    run("Bundled question, answer and acknowledgement",
        [node,"scripts/native_bundle_acceptance.mjs"])
