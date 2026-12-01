"""Create the R6.4 workstation ZIP from project sources and reusable template assets."""
import argparse
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("tools", "tutorial", "pipeline", "agent-workflow", ".github")
SUFFIXES = {".py",".json",".md",".txt",".png",".jpg",".html",".css",".js",".mjs",".yaml",".ps1",".patch"}
TOP_FILES = {".cursorrules",".gitignore",".gitattributes"}
EXCLUDE = {"jobs","node_modules","__pycache__",".git",".venv",".local"}


def build(target):
    if target.suffix.lower() != ".zip" or target.exists():
        raise ValueError("Choose a new ZIP filename")
    files = [p for p in ROOT.iterdir() if p.is_file() and (p.suffix in {".md",".txt",".json"} or p.name in TOP_FILES)]
    for folder in FOLDERS:
        for parent, dirs, names in (ROOT/folder).walk():
            dirs[:] = [d for d in dirs if d not in EXCLUDE and not d.startswith(".") and not (parent/d).is_symlink()]
            files.extend(parent/n for n in names if not n.startswith(".") and Path(n).suffix.lower() in SUFFIXES)
    target.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as scratch:
        staged = Path(scratch)/"workstation.zip"
        manifest = []
        with ZipFile(staged,"w") as out:
            for p in sorted(files):
                if p.is_symlink() or not p.resolve().is_relative_to(ROOT):
                    raise ValueError(f"File points outside project sources: {p}")
                path = p.relative_to(ROOT).as_posix()
                data = p.read_bytes()
                out.writestr(ZipInfo("heaotang-video-kit/"+path),data,compress_type=ZIP_DEFLATED)
                manifest.append(hashlib.sha256(data).hexdigest()+"  "+path)
            out.writestr(ZipInfo("heaotang-video-kit/SHA256SUMS.txt"),"\n".join(manifest)+"\n",compress_type=ZIP_DEFLATED)
        with ZipFile(staged) as check:
            if check.testzip() is not None or len(check.namelist())!=len(manifest)+1:
                raise ValueError("Incomplete workstation archive")
        # Windows rename preserves an existing destination on concurrent builds.
        if target.exists():
            raise FileExistsError(target)
        staged.rename(target)
    print(f"{len(manifest)} files, {target.stat().st_size} bytes: {target.resolve()}")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    build(cli.parse_args().out)
