"""Install a private Android toolchain and build the Pocket Deck debug APK."""
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

PROJECT = Path(__file__).resolve().parent
CACHE = Path.home() / ".pocketdeck-build"
SYSTEM = platform.system()
WINDOWS = SYSTEM == "Windows"
GRADLE = "https://services.gradle.org/distributions/gradle-8.9-bin.zip"

def install(name, url, target, find_root, executable, checksum=None):
    if (target / executable).is_file():
        return
    CACHE.mkdir(exist_ok=True)
    print(f"Downloading {name}…", flush=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        stage = Path(tmp)
        archive = stage / "download"
        with urllib.request.urlopen(url, timeout=90) as response, archive.open("wb") as out:
            shutil.copyfileobj(response, out)
        if checksum:
            with archive.open("rb") as data:
                if hashlib.file_digest(data, "sha256").hexdigest() != checksum:
                    raise ValueError(f"{name} checksum mismatch")
        unpack = stage / "unpack"
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as z:
                z.extractall(unpack)
                if not WINDOWS:
                    for member in z.infolist():
                        if member.external_attr >> 16 & 0o111:
                            (unpack / member.filename).chmod(0o755)
        else:
            with tarfile.open(archive) as tar:
                tar.extractall(unpack, filter="data")
        root = find_root(unpack)
        if not (root / executable).is_file():
            raise ValueError(f"Incomplete {name} distribution")
        target.parent.mkdir(parents=True, exist_ok=True)
        root.rename(target)

def main():
    if sys.version_info < (3, 12):
        raise SystemExit("Use Python 3.12 or newer for this build installer.")
    os_name = {"Windows":"windows", "Darwin":"mac", "Linux":"linux"}[SYSTEM]
    machine = platform.machine().lower()
    arch = {"amd64":"x64","x86_64":"x64","arm64":"aarch64","aarch64":"aarch64"}[machine]
    java = CACHE / "jdk17"
    compiler = Path("bin") / ("javac.exe" if WINDOWS else "javac")
    install("JDK 17", f"https://api.adoptium.net/v3/binary/latest/17/ga/{os_name}/{arch}/jdk/hotspot/normal/eclipse",
            java, lambda p: next(p.rglob(compiler.name)).parent.parent, compiler)
    gradle = CACHE / "gradle-8.9"
    runner = Path("bin") / ("gradle.bat" if WINDOWS else "gradle")
    if not (gradle / runner).exists():
        checksum = urllib.request.urlopen(GRADLE+".sha256",timeout=30).read().decode().strip()
        install("Gradle 8.9", GRADLE, gradle, lambda p:p/"gradle-8.9", runner, checksum)
    sdk = CACHE / "android-sdk"
    cli = sdk / "cmdline-tools/latest"
    manager = Path("bin") / ("sdkmanager.bat" if WINDOWS else "sdkmanager")
    sdk_os = "win" if WINDOWS else os_name
    install("Android command-line tools",
            f"https://dl.google.com/android/repository/commandlinetools-{sdk_os}-11076708_latest.zip",
            cli, lambda p:p/"cmdline-tools", manager)
    env = dict(os.environ, JAVA_HOME=str(java), ANDROID_HOME=str(sdk), ANDROID_SDK_ROOT=str(sdk))
    env["PATH"] = str(java/"bin")+os.pathsep+env["PATH"]
    def run(*args):
        subprocess.run(list(map(str,args)), cwd=PROJECT, env=env, check=True)
    run(cli/manager, f"--sdk_root={sdk}", "--licenses")
    run(cli/manager, f"--sdk_root={sdk}", "platform-tools","platforms;android-35","build-tools;34.0.0")
    run(gradle/runner, ":app:assembleDebug")
    print(PROJECT / "app/build/outputs/apk/debug/app-debug.apk")

if __name__ == "__main__":
    main()
