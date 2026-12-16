"""hf justdownload: justdownload as an hf CLI extension.

On first use it downloads the justdownload release this package pins, checks
it against the sha256 pinned below, and keeps it inside this package's
environment. Every run hands its arguments to that binary unchanged.
"""

import hashlib
import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

VERSION = "v0.1.0"
RELEASE_URL = f"https://github.com/cryguy/justdownload/releases/download/{VERSION}/"

# From the release's SHA256SUMS. A binary that does not match is never run.
SHA256 = {
    "justdownload-darwin-amd64": "f56f4892cee7207183e617120ab43f0536d875f4d7525a0d44a0c0543db24110",
    "justdownload-darwin-arm64": "5ab380f144440c0ae3d8cde61e1ecb99031699afdaf7442b148d8168887caeaf",
    "justdownload-linux-amd64": "407ed09be186c05137a6d86a9d7beed7f292adee1c542d8d432dcfcdc6e789a5",
    "justdownload-linux-arm64": "b52cb999a608e7c06688d633cb15405d5c384667cd43693744fa25d4e1ca26c9",
    "justdownload-windows-amd64.exe": "1316d5091c21e8f0585c40b46b853b63df3cb78c7b7a1da8e9b5cae3f5e74e78",
    "justdownload-windows-arm64.exe": "aa06f478d7a6ed74eb25516a672e888fbd070eb12f64699eb454a645ebf1949a",
}

_SYSTEMS = {"windows": "windows", "darwin": "darwin", "linux": "linux"}
_MACHINES = {"x86_64": "amd64", "amd64": "amd64", "arm64": "arm64", "aarch64": "arm64"}


class ExtensionError(Exception):
    """A failure to print as "hf justdownload: <message>" with exit code 1."""


def asset_name(system: str, machine: str) -> str:
    """The release file built for this system and machine."""
    os_name = _SYSTEMS.get(system.lower())
    arch = _MACHINES.get(machine.lower())
    if os_name is None or arch is None:
        raise ExtensionError(f"justdownload {VERSION} has no build for {system} {machine}")
    name = f"justdownload-{os_name}-{arch}"
    if os_name == "windows":
        name += ".exe"
    return name


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_binary(directory: Path, name: str, fetch=urllib.request.urlopen, log=sys.stderr) -> Path:
    """Return the checked binary in directory, downloading it if it is missing
    or does not match its pinned sha256."""
    target = directory / name
    want = SHA256[name]
    if target.is_file() and sha256_of(target) == want:
        return target
    directory.mkdir(parents=True, exist_ok=True)
    print(f"Downloading justdownload {VERSION} ({name})...", file=log, flush=True)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".download-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as out:
            try:
                with fetch(RELEASE_URL + name, timeout=60) as resp:
                    shutil.copyfileobj(resp, out)
            except OSError as e:
                raise ExtensionError(f"could not download {RELEASE_URL + name}: {e}") from e
        got = sha256_of(Path(tmp))
        if got != want:
            raise ExtensionError(f"{name} has sha256 {got}, expected {want}; it was not run")
        os.chmod(tmp, 0o755)
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return target


def run(binary: Path, args: list) -> int:
    """Run justdownload with args in a process of its own and return its exit
    code, as a shell would report it.

    Ctrl-C reaches justdownload directly from the terminal, and it saves its
    progress before it exits. hf force-kills this process a quarter second
    after Ctrl-C; with exec, that would be justdownload itself, cut off in
    the middle of saving. As a child it outlives us and finishes.
    """
    child = subprocess.Popen([str(binary), *args])
    # Only after the start: a child would inherit an ignored SIGINT.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    code = child.wait()
    if code < 0:
        return 128 - code
    return code


def main() -> None:
    try:
        name = asset_name(platform.system(), platform.machine())
        binary = ensure_binary(Path(sys.prefix) / "justdownload" / VERSION, name)
    except ExtensionError as e:
        print(f"hf justdownload: {e}", file=sys.stderr)
        sys.exit(1)
    sys.exit(run(binary, sys.argv[1:]))


if __name__ == "__main__":
    main()
