"""Install the pinned R6.4 Flow connectors on Windows, or verify an installation offline."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

BUNDLE = Path(__file__).resolve().parent
sys.path.insert(0, str(BUNDLE.parent))
from flow_runtime import CONNECTOR

UPSTREAM = {
    "video": ("https://github.com/GTAI-1/flow-mcp.git", "770e00181390e6a41393be6a185e49e9987fc9c6"),
    "music": ("https://github.com/lifespring90/Flow_Music_MCP.git", "7310157af422406c47c420613fa7ca3d39716595"),
}
WRAPPERS = ("flow.mjs", "ledger.mjs", "profile.ps1", "flow.test.mjs", "ledger.test.mjs")
BUILD_SHA256 = {
    "video":"e020859e98d45237a8079ac184c8722602690f19ae46d219297d74e7f51c10d9",
    "music":"84e140c2b4d294346689ffb67528c005ba1c729f4ff30bba0adf9834721f5ffd",
}


def run(args, cwd):
    subprocess.run(args, cwd=cwd, check=True)


def verify_checkout(repo, revision):
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    if head != revision:
        raise ValueError(f"{repo}: expected {revision}, found {head}")
    run(["git", "apply", "--reverse", "--check", str(BUNDLE / (repo.name + ".patch"))], repo)
    run(["git", "diff", "--exit-code", "HEAD", "--", "package-lock.json", "package.json"], repo)


def install(target, check):
    if sys.platform != "win32":
        raise ValueError("The profile verifier requires Windows and Google Chrome.")
    node = shutil.which("node")
    npm = shutil.which("npm.cmd")
    if not node or not npm or not shutil.which("git"):
        raise ValueError("Install Node.js 24.4+ with npm and Git for Windows, then reopen the terminal.")
    version = subprocess.check_output([node, "-p", "process.versions.node"], text=True).strip()
    if tuple(map(int, version.split(".")[:2])) < (24, 4):
        raise ValueError(f"Node.js 24.4+ required. Found {version}.")
    if target.resolve() == BUNDLE:
        raise ValueError("Select a runtime directory separate from the installation sources.")
    if not check:
        target.mkdir(parents=True, exist_ok=True)
    for name in WRAPPERS:
        dst = target / name
        if dst.exists() or check:
            if (BUNDLE/name).read_text(encoding="utf-8-sig") != dst.read_text(encoding="utf-8-sig"):
                raise ValueError(f"Locally modified wrapper: {dst}")
    for kind, (url, revision) in UPSTREAM.items():
        repo = target / kind
        if not repo.exists() and not check:
            with tempfile.TemporaryDirectory(dir=target) as tmp:
                checkout = Path(tmp) / kind
                run(["git", "init", "--quiet", str(checkout)], target)
                run(["git", "remote", "add", "origin", url], checkout)
                run(["git", "fetch", "--depth=1", "origin", revision], checkout)
                run(["git", "checkout", "--quiet", "--detach", "FETCH_HEAD"], checkout)
                run(["git", "apply", str(BUNDLE / (kind + ".patch"))], checkout)
                verify_checkout(checkout, revision)
                # The membership CLI uses Chrome and ffmpeg; it does not need TTS model downloads.
                run([npm, "ci", "--include=dev", "--ignore-scripts", "--no-audit", "--no-fund"], checkout)
                run([npm, "run", "build"], checkout)
                checkout.rename(repo)
        verify_checkout(repo, revision)
        build = sha256()
        provider = "flow.js" if kind=="video" else "flow-music.js"
        for filename in ("chrome.js", "core.js", provider, "queue.js"):
            data = (repo/"dist"/filename).read_bytes().replace(b"\r\n", b"\n")
            build.update(sha256(data).digest())
        if build.hexdigest() != BUILD_SHA256[kind]:
            raise ValueError(f"Compiled {kind} connector differs from the validated build in {repo}")
        run([node, "--input-type=module", "-e", "await import('./dist/core.js'); (await import('./dist/chrome.js')).chromeExecutable()"], repo)
    for name in WRAPPERS:
        dst = target / name
        if not dst.exists() and not check:
            shutil.copyfile(BUNDLE/name, dst)
    run([node, "--check", "flow.mjs"], target)
    run([node, "--test", "ledger.test.mjs"], target)
    print(f"Verified R6.4 connector, Node {version}: {target/'flow.mjs'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=CONNECTOR.parent, help="Installed connector directory")
    parser.add_argument("--check", action="store_true", help="Verify without downloads, browser access or account requests")
    args = parser.parse_args()
    try:
        install(args.target.resolve(), args.check)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Flow connector: {exc}\n")
