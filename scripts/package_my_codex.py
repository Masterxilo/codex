"""Stage a private, local my-codex build with voice. Run from the checkout root."""

import argparse
import json
import os
from pathlib import Path
import platform
import re
import struct
import shutil
import subprocess
import sys
import tempfile
import tomllib

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path("third_party/voice").resolve()))
from package_runtime import runtime_files
from runtime import digest

WINDOWS = sys.platform == "win32"
SUFFIX = ".exe" if WINDOWS else ""
TARGET = "x86_64-pc-windows-msvc" if WINDOWS else "x86_64-unknown-linux-gnu"


LIBRARIES = {
    "GLIB_2_0": "glib-2.0",
    "GOBJECT_2_0": "gobject-2.0",
    "GIO_2_0": "gio-2.0",
    "GSTREAMER_1_0": "gstreamer-1.0",
    "GSTREAMER_APP_1_0": "gstapp-1.0",
    "GSTREAMER_AUDIO_1_0": "gstaudio-1.0",
    "GSTREAMER_BASE_1_0": "gstbase-1.0",
}


def windows_import_lib(dll: Path, dest: Path, name: str) -> None:
    # Keep data exports distinct from functions when generating MSVC import libraries.
    data = dll.read_bytes()
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    machine, count, size = struct.unpack_from("<HH12xH", data, pe + 4)
    if machine != 0x8664 or data[pe:pe + 4] != b"PE\0\0":
        raise ValueError(f"Expected an x64 DLL: {dll}")
    sections = [
        struct.unpack_from("<8sII", data, pe + 24 + size + i * 40) for i in range(count)
    ]
    output = subprocess.check_output(["dumpbin.exe", "/nologo", "/exports", dll], text=True)
    exports = []
    for rva, symbol in re.findall(r"^\s*\d+\s+\w+\s+([\da-fA-F]{8})\s+(\w+)\s*$", output, re.M):
        section, = [s.rstrip(b"\0") for s, length, start in sections
                    if start <= int(rva, 16) < start + length]
        if section not in (b".text", b".data", b".rdata"):
            raise ValueError(f"Unexpected export section in {dll}")
        exports.append(symbol + ("" if section == b".text" else " DATA"))
    total = re.search(r"(\d+) number of names", output)
    if not exports or not total or len(exports) != int(total[1]):
        raise ValueError(f"Incomplete export table in {dll}")
    definition = dest / f"{name}.def"
    definition.write_text(f"LIBRARY {dll.name}\nEXPORTS\n" + "\n".join(exports) + "\n", encoding="ascii")
    subprocess.run(["lib.exe", "/nologo", "/machine:x64", f"/def:{definition}", f"/out:{name}.lib"],
                   cwd=dest, check=True)


def build_host(runtime: Path, target: Path, config: Path | None) -> Path:
    env = os.environ.copy()
    with tempfile.TemporaryDirectory() as tmp:
        links = Path(tmp).resolve()
        for key, name in LIBRARIES.items():
            if WINDOWS:
                windows_import_lib(runtime / "bin" / f"{name}-0.dll", links, name)
            else:
                (links / f"lib{name}.so").symlink_to(runtime / "lib" / f"lib{name}.so.0")
            prefix = f"SYSTEM_DEPS_{key}_"
            env[prefix + "NO_PKG_CONFIG"] = "1"
            env[prefix + "LIB"] = name
            env[prefix + "SEARCH_NATIVE"] = str(links)
        command = ["cargo"]
        if config:
            command += ["--config", str(config.resolve(strict=True))]
        command += ["rustc", "--locked", "--release", "--target-dir", str(target),
                    "--package", "codex-voice-host", "--bin", "codex-voice-host"]
        if not WINDOWS:
            command += ["--", "-C", "link-arg=-Wl,-rpath,$ORIGIN/../lib"]
        subprocess.run(command, cwd="codex-rs", env=env, check=True)
    return target / "release" / f"codex-voice-host{SUFFIX}"


def check_voice(helper: Path) -> None:
    # Exercise the production handshake and plugin loader without opening devices.
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        "SYSTEMROOT", "WINDIR", "USERPROFILE", "HOME", "TEMP", "TMP", "TMPDIR"
    }}
    env.update(GST_PLUGIN_PATH="", GST_PLUGIN_PATH_1_0="", GST_PLUGIN_SYSTEM_PATH="",
               GST_PLUGIN_SYSTEM_PATH_1_0="", GST_REGISTRY="NUL" if WINDOWS else "/dev/null",
               GST_REGISTRY_UPDATE="no", GST_REGISTRY_FORK="no")
    with subprocess.Popen([helper], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env) as proc:
        def exchange(request, expected):
            data = json.dumps(request).encode()
            proc.stdin.write(len(data).to_bytes(4, "big") + data)
            proc.stdin.flush()
            size = int.from_bytes(proc.stdout.read(4), "big")
            if not 0 < size <= 131072 or json.loads(proc.stdout.read(size)) != {"type": expected}:
                raise RuntimeError(f"Voice host did not return {expected}")

        exchange({"type": "hello", "protocol": 1, "buildCommit": "dev"}, "ready")
        exchange({"type": "initializeRuntime"}, "runtimeReady")
        exchange({"type": "close"}, "closed")
        if proc.wait(timeout=10):
            raise RuntimeError("Voice host failed on shutdown")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True, help="Matching official Codex package root")
    parser.add_argument("--output", type=Path, required=True, help="Fresh local staging directory")
    parser.add_argument("--release-dir", type=Path, default=Path("codex-rs/target/release"))
    parser.add_argument("--config", type=Path, help="Cargo configuration file for the helper build")
    parser.add_argument("--target-dir", type=Path, default=Path("codex-rs/target"),
                        help="Cargo output root for the helper build")
    parser.add_argument("--host", type=Path, help="Voice helper built from the same source as the CLI")
    args = parser.parse_args()

    if sys.platform not in ("win32", "linux") or platform.machine().lower() not in ("amd64", "x86_64"):
        parser.error("Requires x86-64 Windows or GNU/Linux")
    source = args.runtime.resolve(strict=True)
    voice = Path("codex-resources/voice")
    out = args.output.absolute()
    if os.getenv("STABLE_GIT_COMMIT"):
        parser.error("Use unstamped local Cargo builds for both CLI and helper")
    release = args.release_dir.resolve(strict=True)
    version = tomllib.loads(Path("codex-rs/Cargo.toml").read_text())["workspace"]["package"]["version"]
    metadata = json.loads((source / "codex-package.json").read_bytes())
    receipt = json.loads((source / voice / "runtime.json").read_bytes())
    base = subprocess.check_output(["git", "rev-parse", "HEAD~3"], text=True).strip()
    if (version == "0.0.0" or metadata["version"] != version or receipt["sourceCommit"] != base
            or metadata["target"].replace("-musl", "-gnu") != TARGET):
        parser.error("Use my-codex-release and the corresponding official package")
    if out.exists() or out.is_symlink() or out.resolve().is_relative_to(source):
        parser.error("Use a new output directory outside the official package")
    files = runtime_files(source / voice, TARGET, public_release=True)
    name = f"codex-voice-host{SUFFIX}"
    host = args.host or build_host(source / voice, args.target_dir.resolve(), args.config)
    out.mkdir()

    def copy(src, relative):
        dest = out / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        if digest(src) != digest(dest):
            raise ValueError(f"Copy mismatch for {relative}")

    for binary in ("codex", "codex-code-mode-host"):
        copy(release / (binary + SUFFIX), "bin/" + binary + SUFFIX)
    for binary in (("codex-command-runner.exe", "codex-windows-sandbox-setup.exe") if WINDOWS else ("bwrap",)):
        copy(release / binary, "codex-resources/" + binary)
    rg = "codex-path/rg" + SUFFIX
    copy(source / rg, rg)
    for path in files:
        copy(source / voice / path, voice / path)
    if runtime_files(out / voice, TARGET, public_release=True) != files:
        raise ValueError("Voice runtime changed during staging")
    for item in ("NOTICE.md", "sources.json", "windows-crt.json"):
        if (source / voice / item).is_file():
            copy(source / voice / item, voice / item)
    shutil.copytree(source / voice / "licenses", out / voice / "licenses")
    copy(host, voice / "bin" / name)
    check_voice(out / voice / "bin" / name)

    cli = "bin/codex" + SUFFIX
    layout = dict(layoutVersion=1, variant="codex", version=version, target=TARGET,
                  entrypoint=cli, resourcesDir="codex-resources", pathDir="codex-path")
    (out / "codex-package.json").write_text(json.dumps(layout, indent=2) + "\n")
    with tempfile.TemporaryDirectory() as home:
        config = Path(home) / ".codex"
        tmp = Path(home) / "tmp"
        config.mkdir()
        tmp.mkdir()
        env = dict(os.environ, HOME=home, USERPROFILE=home, CODEX_HOME=str(config),
                   TMPDIR=str(tmp), TEMP=str(tmp), TMP=str(tmp))
        result = subprocess.check_output([out / cli, "--version"], text=True, env=env)
    if result.strip() != f"codex-cli {version}":
        raise ValueError("CLI version does not match source")
    print(f"{result.strip()}  SHA256 {digest(out / cli)}  voice runtime initialized")


if __name__ == "__main__":
    main()
