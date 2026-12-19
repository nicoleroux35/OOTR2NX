#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OOTR2NX - graphical assistant (Windows/Linux) for the Zelda OOT fork (EVT204).

It starts from a .nup file, prod.keys and an SD card (or a Switch over FTP/USB)
and runs the whole build: NUP extraction, runtime + NSP, shaders, movies,
prepared RomFS image, game.ini, ZBIC main preparation and copy to the card.

GUI usage:  python o2n_auto.py
CLI usage:  python o2n_auto.py --cli --nup ... --keys ... --sd D:\
"""
import fnmatch
import argparse
import hashlib
import json
import os
import platform
import queue
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

APP_NAME = "OOTR2NX"
APP_VERSION = "1.0"
PROFILE = "games/oot-test"
UPDATE = 131072
EXPECTED_NSP = "Zelda Ocarina of Time.nsp"
HERE = Path(__file__).resolve().parent
BUNDLED_REPO = HERE / "payload" / "OOTR2NX-main"
IS_WIN = os.name == "nt"


# ----------------------------------------------------------------------------- config
def config_dir():
    if IS_WIN:
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "OOTR2NX"
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "ootr2nx"


def config_file():
    return config_dir() / "config.json"


def _find_files(root, name, max_depth=4):
    out = []
    root = Path(root)
    if not root.is_dir():
        return out
    root_depth = len(root.resolve().parts)
    for dp, dirs, files in os.walk(root):
        dp = Path(dp)
        try:
            depth = len(dp.resolve().parts) - root_depth
        except OSError:
            continue
        if depth >= max_depth:
            dirs[:] = []
        dirs[:] = [d for d in dirs if d not in (".git", "external", "third_party", "build", "emuMMC", "Nintendo", "$RECYCLE.BIN", "System Volume Information")]
        for f in files:
            if fnmatch.fnmatch(f.lower(), name.lower()):
                out.append(str(dp / f))
    return out


def _find_removable_windows():
    drives = []
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        k32.GetLogicalDrives.restype = ctypes.c_uint
        k32.GetDriveTypeW.argtypes = [ctypes.c_wchar_p]
        k32.GetDriveTypeW.restype = ctypes.c_uint
        k32.GetVolumeInformationW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint,
                                               ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                               ctypes.c_wchar_p, ctypes.c_uint]
        mask = k32.GetLogicalDrives()
        for i in range(26):
            if not (mask >> i) & 1:
                continue
            root = chr(65 + i) + ":\\"
            # DRIVE_REMOVABLE = 2
            if k32.GetDriveTypeW(root) == 2:
                label = ""
                try:
                    buf = ctypes.create_unicode_buffer(261)
                    fs = ctypes.create_unicode_buffer(261)
                    if k32.GetVolumeInformationW(root, buf, 261, None, None, None, fs, 261):
                        label = buf.value
                except Exception:
                    pass
                drives.append((root, label))
    except Exception:
        pass
    return drives


def _find_removable_linux():
    out = []
    user = os.environ.get("USER", "")
    candidates = [f"/media/{user}", os.path.join("/run", "media", user), "/media", "/mnt"]
    seen = set()
    for base in candidates:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            p = os.path.join(base, name)
            if os.path.isdir(p) and p not in seen and not os.path.islink(p):
                # skip ordinary WSL/Windows mount points
                if os.path.isdir(os.path.join(p, "switch")) or name.lower() not in ("c", "d", "wsl"):
                    seen.add(p)
                    out.append((p, name))
    return out


def detect_removable():
    return _find_removable_windows() if IS_WIN else _find_removable_linux()


def default_config():
    repo = ""
    if (BUNDLED_REPO / "games" / "oot-test" / "profile.ini").is_file():
        repo = str(BUNDLED_REPO)
    out = str(HERE.parent / "output")
    dump = ""
    # dump already extracted beside the project (e.g. .../Ounce2NX/ocarina-dump)
    for c in (HERE.parent.parent / "ocarina-dump", HERE.parent / "ocarina-dump"):
        if (c / "updates" / str(UPDATE) / "exefs" / "main").is_file():
            dump = str(c)
            break
    if not dump:
        dump = str(Path(out) / "dump")
    nup = ""
    keys = ""
    # Look in the portable folder and in its parent (e.g. .../Ounce2NX).
    search_roots = (HERE.parent, HERE.parent.parent)
    nups = []
    for sr in search_roots:
        nups += _find_files(sr, "*.nup", max_depth=3)
    if len(nups) == 1:
        nup = nups[0]
    for sr in search_roots:
        for k in (sr / "prod.keys",):
            if k.is_file():
                keys = str(k)
                break
        if keys:
            break
    if not keys:
        ks = []
        for sr in search_roots:
            ks += _find_files(sr, "prod.keys", max_depth=2)
        if ks:
            keys = ks[0]
    rem = detect_removable()
    sd = rem[0][0] if rem else ""
    cfg = {
        "nup": nup, "keys": keys, "repo": repo, "out_dir": out, "dump_dir": dump,
        "target_mode": "sd", "sd_path": sd,
        "ftp_host": "", "ftp_port": "5000", "ftp_user": "anonymous", "ftp_pass": "",
        "clean_old": True, "ffmpeg_dir": "", "jobs": 6, "mem_gib": 6,
        "wsl_distro": "Ubuntu",
    }
    return cfg


def load_config():
    cfg = default_config()
    try:
        saved = json.loads(config_file().read_text(encoding="utf-8"))
        if isinstance(saved, dict):
            for k, v in saved.items():
                if k in cfg:
                    cfg[k] = v
    except (OSError, ValueError):
        pass
    if (BUNDLED_REPO / "games" / "oot-test" / "profile.ini").is_file():
        cfg["repo"] = str(BUNDLED_REPO)
    return cfg


def save_config(cfg):
    try:
        config_dir().mkdir(parents=True, exist_ok=True)
        config_file().write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


# ----------------------------------------------------------------------------- helpers
def wsl_path(p):
    """C:\\path\\x -> /mnt/c/path/x (Linux path)."""
    p = os.path.abspath(str(p))
    drive, rest = os.path.splitdrive(p)
    if drive:
        return "/mnt/" + drive[0].lower() + rest.replace("\\", "/")
    return p.replace("\\", "/")


def msys_path(p):
    """C:\\path\\x -> /c/path/x (MSYS2 paths)."""
    p = os.path.abspath(str(p))
    drive, rest = os.path.splitdrive(p)
    if drive:
        return "/" + drive[0].lower() + rest.replace("\\", "/")
    return p.replace("\\", "/")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(4 << 20), b""):
            h.update(b)
    return h.hexdigest()


class Cancelled(Exception):
    pass


class Runner:
    def __init__(self, wsl_distro="Ubuntu"):
        self.wsl_distro = wsl_distro
        self.proc = None
        self.stop = False
        self.log_cb = lambda s: None
        self.progress_cb = lambda frac, text: None
        self._lock = threading.Lock()

    def cancel(self):
        self.stop = True
        with self._lock:
            p = self.proc
        if p and p.poll() is None:
            try:
                if IS_WIN:
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    p.kill()
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass

    def run(self, argv, cwd=None, env=None, label=None, parse=None, shell=False):
        if self.stop:
            raise Cancelled()
        if label:
            self.log_cb("== " + label)
        self.log_cb("$ " + (argv if isinstance(argv, str) else " ".join(str(a) for a in argv)))
        creationflags = 0
        if IS_WIN:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        p = subprocess.Popen(argv, cwd=cwd, env=env, shell=shell, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace", bufsize=1,
                             creationflags=creationflags)
        with self._lock:
            self.proc = p
        try:
            for line in iter(p.stdout.readline, ""):
                if self.stop:
                    raise Cancelled()
                line = line.rstrip("\r\n")
                if parse is not None:
                    out = parse(line)
                    if out is None:
                        continue
                    line = out
                if line:
                    self.log_cb(line)
            rc = p.wait()
        finally:
            with self._lock:
                self.proc = None
            try:
                p.stdout.close()
            except Exception:
                pass
        if self.stop:
            raise Cancelled()
        return rc

    def wsl(self, script, label=None, parse=None):
        cmd = ["wsl.exe", "-d", self.wsl_distro, "--", "bash", "-lc", script]
        return self.run(cmd, label=label, parse=parse)


# ----------------------------------------------------------------------------- pipeline
class Pipeline:
    def __init__(self, cfg, runner, log, progress=None):
        self.cfg = cfg
        self.runner = runner
        self.runner.log_cb = log
        self.log = log
        self.ui_progress = progress or (lambda frac, text: None)
        self.repo = Path(cfg["repo"]).resolve()
        self.out = Path(cfg["out_dir"]).resolve()
        self.dump = Path(cfg["dump_dir"]).resolve() if cfg.get("dump_dir") else self.out / "dump"
        self.packs = self.out / "packs"
        self.work = self.out / "work"
        self.profile_dir = self.repo / PROFILE
        self.exe_dir = self.dump / "updates" / str(UPDATE) / "exefs"
        self.romfs_dir = self.dump / "updates" / str(UPDATE) / "romfs"
        self.image_dir = self.dump / "updates" / str(UPDATE) / "romfs.o2n-image"
        self.wsl_distro = cfg.get("wsl_distro") or "Ubuntu"
        self.jobs = int(cfg.get("jobs") or 6)
        self.mem_gib = int(cfg.get("mem_gib") or 6)
        self.wsl_home_val = None
        self.nsp_path = None
        # On Windows the package provides everything to run natively (without WSL):
        # bundled Python, Windows uam/xlate, ffmpeg, texconv, astcenc, libzstd/zbic, image tool.
        self.native_win = IS_WIN and self._payload_win_ready()
        self.use_wsl = IS_WIN and not self.native_win
        self._win_env_cache = None
        if self.native_win:
            self.wsl_repo = str(self.repo)
            self.wsl_out = str(self.out)
            self.wsl_packs = str(self.packs)
            self.wsl_dump = str(self.dump)
            self.wsl_image = str(self.image_dir)
            self.wsl_extract = str(self.work / "extract")
            self.wsl_shader_work = str(self.work / "shaders")
            self.wsl_romfs_work = str(self.work / "romfs-prep")
        elif IS_WIN:
            self.wsl_repo = wsl_path(self.repo)
            self.wsl_out = wsl_path(self.out)
            self.wsl_packs = wsl_path(self.packs)
            self.wsl_dump = wsl_path(self.dump)
            self.wsl_image = wsl_path(self.image_dir)
            self.wsl_extract = None  # set via wsl_home()
            self.wsl_shader_work = None
            self.wsl_romfs_work = None
        else:
            self.wsl_repo = str(self.repo)
            self.wsl_out = str(self.out)
            self.wsl_packs = str(self.packs)
            self.wsl_dump = str(self.dump)
            self.wsl_image = str(self.image_dir)
            self.wsl_extract = str(self.work / "extract")
            self.wsl_shader_work = str(self.work / "shaders")
            self.wsl_romfs_work = str(self.work / "romfs-prep")
        self._step_base = 0.0
        self._step_span = 1.0

    def _payload_win_ready(self):
        p = HERE / "payload"
        need = [
            p / "python-win/python.exe",
            p / "runtime/o2n-game.nso",
            p / "bin/win/hacbrewpack.exe",
            p / "bin/win/nacptool.exe",
            p / "bin/win/npdmtool.exe",
            p / "bin/win/o2n-uam-win.exe",
            p / "bin/win/libzstd.dll",
            p / "bin/win/zbic.dll",
            p / "bin/win/texconv.exe",
            p / "bin/win/astcenc.exe",
            p / "bin/win/o2n_romfs_image.exe",
            p / "xlate-win/o2n_xlate.dll",
            p / "xlate-win/o2n_xlate.exe",
        ]
        return all(x.is_file() for x in need)

    def native_env(self):
        if self._win_env_cache is not None:
            return dict(self._win_env_cache)
        env = dict(os.environ)
        if self.native_win:
            p = HERE / "payload"
            bindir = p / "bin" / "win"
            env["PATH"] = str(bindir) + os.pathsep + env.get("PATH", "")
            env["O2N_BIN_DIR"] = str(bindir)
            env["O2N_TEXCONV"] = str(bindir / "texconv.exe")
            site = p / "python-win" / "Lib" / "site-packages"
            if site.is_dir():
                env["PYTHONPATH"] = str(site) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        else:
            env["PATH"] = (str(Path.home() / ".local" / "bin") + os.pathsep +
                           str(HERE / "payload" / "bin" / "linux") + os.pathsep +
                           env.get("PATH", ""))
        self._win_env_cache = env
        return dict(env)

    def emit(self, frac, text=None):
        f = self._step_base + max(0.0, min(1.0, frac)) * self._step_span
        self.ui_progress(f, text)

    # -- small helpers -------------------------------------------------
    def _wsl_sub(self, args, timeout=60):
        try:
            return subprocess.run(["wsl.exe", "-d", self.wsl_distro, "--"] + args,
                                  capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=timeout)
        except Exception:
            return None

    def wsl_home(self):
        if self.wsl_home_val is None:
            r = self._wsl_sub(["bash", "-lc", 'printf %s "$HOME"'])
            self.wsl_home_val = (r.stdout.strip() if r and r.returncode == 0 and r.stdout.strip() else os.path.join("/home", "user"))
        return self.wsl_home_val

    def wsl_ping(self):
        r = self._wsl_sub(["bash", "-lc", "true"], timeout=20)
        return bool(r and r.returncode == 0)

    def wsl_test(self, flag, path):
        r = self._wsl_sub(["test", flag, path], timeout=20)
        return bool(r and r.returncode == 0)

    def _wsl_quote(self, s):
        return shlex.quote(str(s))

    def _init_wsl_paths(self):
        if not IS_WIN:
            return
        h = self.wsl_home()
        base = h + "/o2n-auto"
        self.wsl_extract = base + "/extract"
        self.wsl_shader_work = base + "/shaders"
        self.wsl_romfs_work = base + "/romfs-prep"

    def native_python(self):
        return sys.executable

    def run_native_py(self, script, args, cwd=None, env=None, label=None, parse=None):
        cmd = [self.native_python(), str(script)] + [str(a) for a in args]
        if env is None and self.native_win:
            env = self.native_env()
        return self.runner.run(cmd, cwd=str(cwd or self.repo), env=env, label=label, parse=parse)

    def run_wsl_py(self, args, label=None, parse=None, env_prefix=""):
        if not self.wsl_ping():
            raise RuntimeError("WSL (%s) was not found or does not start. Install WSL2 + Ubuntu, "
                               "or use Linux." % self.wsl_distro)
        q = " ".join(self._wsl_quote(a) for a in args)
        script = ('export PATH="$HOME/.local/bin:$PATH"; %s cd %s && python3 %s'
                  % (env_prefix, self._wsl_quote(self.wsl_repo), q))
        return self.runner.wsl(script, label=label, parse=parse)

    def run_linux_py(self, args, label=None, parse=None, env=None):
        cmd = ["python3"] + [str(a) for a in args]
        return self.runner.run(cmd, cwd=str(self.repo), env=env, label=label, parse=parse)

    def _ensure_linux_python(self, packages):
        """Install missing Python modules on the Linux/WSL side with pip --user when needed."""
        if not packages:
            return
        if IS_WIN:
            if not self.wsl_ping():
                return
            have = self._wsl_sub(["bash", "-lc",
                                  'python3 -c "import lz4, numpy" 2>/dev/null && echo OK'], timeout=30)
            if have and have.returncode == 0 and "OK" in have.stdout:
                # also check zstd (stdlib 3.14+ or backports.zstd)
                z = self._wsl_sub(["bash", "-lc",
                                   'python3 -c "import compression.zstd" 2>/dev/null || python3 -c "import backports.zstd" 2>/dev/null; echo $?'], timeout=30)
                if z and z.stdout.strip().endswith("0"):
                    return
            self.log("Installing Python modules in WSL (lz4, numpy, backports.zstd)...")
            self.runner.wsl('python3 -m pip install --user --break-system-packages '
                            'lz4 numpy backports.zstd >/dev/null 2>&1 || true')
        else:
            for pkg in packages:
                r = subprocess.run([sys.executable, "-c", "import " + pkg.replace("-", "_")],
                                   capture_output=True)
                if r.returncode != 0:
                    self.log("Installing Python module %s (pip --user)..." % pkg)
                    self.runner.run([sys.executable, "-m", "pip", "install", "--user",
                                     "--break-system-packages", pkg], label=None)

    def _ensure_linux_gui_deps(self, need_astc=False, need_numpy=False):
        if not IS_WIN:
            self._ensure_linux_python([p for p, need in (("lz4", True), ("numpy", need_numpy)) if need])
            if need_numpy:
                for p in ("zstd", "backports"):
                    pass
            if need_astc:
                bundled = HERE / "payload" / "bin" / "linux" / "astcenc"
                if bundled.is_file():
                    try:
                        os.chmod(bundled, 0o755)
                    except OSError:
                        pass
                if not shutil.which("astcenc") and not (Path.home() / ".local/bin/astcenc").is_file() and not bundled.is_file():
                    self._download_astcenc_native()
            return
        if not self.wsl_ping():
            return
        pkgs = "lz4 backports.zstd" + (" numpy" if need_numpy else " numpy")
        chk = self._wsl_sub(["bash", "-lc",
                             'python3 -c "import lz4, numpy" 2>/dev/null; echo $?'], timeout=30)
        if chk and chk.stdout.strip().splitlines()[-1:] == ["0"]:
            pass
        else:
            self.log("Installing Python modules in WSL (lz4, numpy, backports.zstd)...")
            self.runner.wsl('python3 -m pip install --user --break-system-packages '
                            'lz4 numpy backports.zstd >/dev/null 2>&1 || true')
        if need_numpy:
            # libzstd / EGL come from system packages; check them
            r = self._wsl_sub(["bash", "-lc",
                               'python3 - <<\'PY\'\nimport ctypes\ntry:\n ctypes.CDLL("libzstd.so.1"); ctypes.CDLL("libEGL.so.1"); print("OK")\nexcept OSError as e:\n print("MISSING", e)\nPY'], timeout=30)
            if r and "MISSING" in r.stdout:
                self.log("WARNING: missing system libraries in WSL (libzstd / libEGL).")
                self.log("  Run: wsl -d %s -u root -- apt-get update && wsl -d %s -u root -- apt-get install -y libzstd1 libegl-mesa0 libgl1-mesa-dri" % (self.wsl_distro, self.wsl_distro))
        if need_astc:
            r = self._wsl_sub(["bash", "-lc", 'command -v astcenc || test -x "$HOME/.local/bin/astcenc"'], timeout=20)
            if not (r and r.returncode == 0):
                self.log("astcenc not found in WSL: downloading...")
                script = (
                    'mkdir -p "$HOME/.local/bin" /tmp/o2n-astc && cd /tmp/o2n-astc && '
                    'curl -fsSL -o a.zip https://github.com/ARM-software/astc-encoder/releases/download/5.7.1/astcenc-5.7.1-linux-x64.zip && '
                    'python3 - <<\'PY\'\nimport zipfile, os, shutil\nz=zipfile.ZipFile("a.zip")\n'
                    'names=[n for n in z.namelist() if n.endswith("astcenc-avx2")]\n'
                    'open(os.path.expanduser("~/.local/bin/astcenc"),"wb").write(z.read(names[0]))\n'
                    'os.chmod(os.path.expanduser("~/.local/bin/astcenc"),0o755)\nPY\n'
                )
                self.runner.wsl(script)
                r = self._wsl_sub(["bash", "-lc", 'test -x "$HOME/.local/bin/astcenc"'], timeout=20)
                if not (r and r.returncode == 0):
                    self.log("WARNING: astcenc could not be installed; the diet will fail if the game contains ASTC textures.")
                else:
                    self.log("astcenc installed in WSL (~/.local/bin/astcenc).")

    def _download_astcenc_native(self):
        self.log("astcenc not found: downloading...")
        url = "https://github.com/ARM-software/astc-encoder/releases/download/5.7.1/astcenc-5.7.1-linux-x64.zip"
        try:
            tmp = tempfile.mkdtemp(prefix="o2n-astc-")
            z = os.path.join(tmp, "a.zip")
            self.runner.run(["bash", "-lc", "curl -fsSL -o %s %s" % (shlex.quote(z), url)])
            import zipfile
            with zipfile.ZipFile(z) as zf:
                name = [n for n in zf.namelist() if n.endswith("astcenc-avx2")][0]
                dst = Path.home() / ".local/bin/astcenc"
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(zf.read(name))
                dst.chmod(0o755)
            self.log("astcenc installed in ~/.local/bin/astcenc")
        except Exception as e:
            self.log("WARNING: could not install astcenc (%s)" % e)

    # -- steps --------------------------------------------------------------
    def step_check_env(self):
        self.log("System: %s %s | Python %s" % (platform.system(), platform.release(), platform.python_version()))
        if not (self.profile_dir / "profile.ini").is_file():
            raise RuntimeError("Bundled profile not found: %s/profile.ini (re-extract the portable package)" % self.profile_dir)
        self.log("Profile: %s" % self.profile_dir)
        if IS_WIN:
            ok = self.wsl_ping()
            self.log("WSL (%s): %s" % (self.wsl_distro, "OK" if ok else "UNAVAILABLE"))
        self.log("Output: %s" % self.out)

    def step_extract_nup(self):
        nup = Path(self.cfg.get("nup") or "")
        if not nup.is_file():
            raise RuntimeError(".nup file not found: %s" % nup)
        exefs_main = self.exe_dir / "main"
        if exefs_main.is_file() and self.romfs_dir.is_dir():
            self.log("Dump already extracted, skipping extraction: %s" % self.dump)
            return
        self.dump.mkdir(parents=True, exist_ok=True)
        rc = self.run_native_py(self.repo / "tools/host/o2n_nup.py",
                               ["extract", str(nup), str(self.dump), "--version", str(UPDATE)],
                               label="Extracting NUP (update %d)" % UPDATE)
        if rc != 0 and not exefs_main.is_file():
            # Python without zstd (Windows < 3.14 or Linux): install/retry
            if IS_WIN and self.wsl_ping():
                self.log("Retrying NUP extraction in WSL (backports.zstd)...")
                self._ensure_linux_python(["lz4", "numpy", "backports.zstd"])
                script = ('cd %s && python3 tools/host/o2n_nup.py extract %s %s --version %d'
                          % (self._wsl_quote(self.wsl_repo), self._wsl_quote(wsl_path(nup)),
                             self._wsl_quote(wsl_path(self.dump)), UPDATE))
                rc = self.runner.wsl(script, label="Extracting NUP in WSL")
            else:
                self._ensure_linux_python(["lz4", "numpy", "backports.zstd"])
                if not exefs_main.is_file():
                    rc = self.run_native_py(self.repo / "tools/host/o2n_nup.py",
                                            ["extract", str(nup), str(self.dump), "--version", str(UPDATE)],
                                            label="Extracting NUP (retry)")
        if not exefs_main.is_file():
            raise RuntimeError("NUP extraction failed (code %s). "
                               "Check that Python 3.14+ or backports.zstd is installed." % rc)

    def step_check_dump(self):
        if not (self.exe_dir / "main").is_file() or not self.romfs_dir.is_dir():
            raise RuntimeError("Incomplete dump: %s" % (self.dump / "updates" / str(UPDATE)))
        code = ("import sys; sys.path.insert(0, 'scripts'); import o2n_profile as P; "
                "bad = P.dump_mismatch('games/oot-test/profile.ini', sys.argv[1]); "
                "print('MISMATCH=' + str(bad)); sys.exit(0 if bad is None else 3)")
        cmd = [sys.executable, "-c", code, str(self.exe_dir)]
        r = subprocess.run(cmd, cwd=str(self.repo), capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.log((r.stdout or r.stderr).strip())
        if r.returncode != 0:
            raise RuntimeError("This dump is not update %d expected by the profile (different module_id)." % UPDATE)

    def step_config_fork(self):
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self.packs.mkdir(parents=True, exist_ok=True)
        self.work.mkdir(parents=True, exist_ok=True)
        local = "exefs = %s\nshader_pack = %s\nmovie_pack = %s\n" % (
            self.exe_dir, self.packs / "shaders.pack", self.packs / "movies.pack")
        icon = HERE / "assets" / "icon.jpg"
        if icon.is_file():
            local += "icon = %s\n" % icon
        (self.profile_dir / "local.ini").write_text(local, encoding="utf-8")
        hb = "external/bin/hacbrewpack.exe" if IS_WIN else "external/bin/hacbrewpack"
        envtxt = ('O2N_KEYS="%s"\nO2N_HACBREWPACK="%s"\nO2N_OUTPUT=""\n'
                  % (self.cfg.get("keys", ""), hb))
        (self.repo / ".env").write_text(envtxt, encoding="utf-8")
        self.log("local.ini and .env written to the repository.")

    def _ensure_external_tools(self):
        bindir = self.repo / "external/bin"
        bindir.mkdir(parents=True, exist_ok=True)
        pay = HERE / "payload/bin" / ("win" if IS_WIN else "linux")
        names = ["hacbrewpack.exe", "nacptool.exe", "npdmtool.exe"] if IS_WIN else ["hacbrewpack", "nacptool", "npdmtool"]
        for n in names:
            dst = bindir / n
            if not dst.is_file() and (pay / n).is_file():
                shutil.copyfile(pay / n, dst)
                try:
                    os.chmod(dst, 0o755)
                except OSError:
                    pass
                self.log("Tool copied from payload: %s" % n)
        # patched uam for the runtime (info only)
        if not (bindir / ("o2n-uam" if not IS_WIN else "o2n-uam")).exists():
            if (HERE / "payload/bin/win/o2n-uam").is_file():
                pass

    def _ensure_runtime(self):
        nso = self.repo / "build/o2n-game.nso"
        npdm = self.repo / "build/o2n-game.npdm"
        if nso.is_file():
            return nso, npdm
        pay = HERE / "payload/runtime"
        if (pay / "o2n-game.nso").is_file():
            (self.repo / "build").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pay / "o2n-game.nso", nso)
            if (pay / "o2n-game.npdm").is_file():
                shutil.copyfile(pay / "o2n-game.npdm", npdm)
            self.log("Prebuilt runtime copied from payload.")
            return nso, npdm
        if self.native_win:
            raise RuntimeError("Runtime missing and payload incomplete (runtime/o2n-game.nso missing).")
        # try building from sources
        self.log("Runtime missing: trying to build...")
        if IS_WIN:
            msys = Path(r"C:\devkitPro\msys2\usr\bin\bash.exe")
            if not msys.is_file():
                raise RuntimeError("build/o2n-game.nso missing and devkitPro not found (C:\\devkitPro).")
            script = "cd %s && source scripts/env.sh && make -C app FRONT=game -j4" % shlex.quote(msys_path(self.repo))
            rc = self.runner.run([str(msys), "-lc", script], label="Building runtime (MSYS2)")
        else:
            script = "cd %s && source scripts/env.sh && make -C app FRONT=game -j4" % shlex.quote(str(self.repo))
            rc = self.runner.run(["bash", "-lc", script], label="Building runtime")
        if rc != 0 or not nso.is_file():
            raise RuntimeError("Runtime build failed (code %s)." % rc)
        return nso, npdm

    def step_runtime_nsp(self):
        self._ensure_external_tools()
        nso, npdm = self._ensure_runtime()
        nsp = self.repo / "build/games" / EXPECTED_NSP
        icon = HERE / "assets" / "icon.jpg"
        newest_input = max(nso.stat().st_mtime, npdm.stat().st_mtime if npdm.exists() else 0,
                           icon.stat().st_mtime if icon.is_file() else 0)
        if nsp.is_file() and nsp.stat().st_mtime >= newest_input:
            self.nsp_path = nsp
            self.log("NSP already up to date: %s" % nsp)
            return
        keys = self.cfg.get("keys") or ""
        if not Path(keys).is_file():
            raise RuntimeError("prod.keys not found: %s" % keys)
        env = dict(os.environ)
        env["O2N_KEYS"] = str(keys)
        bindir = self.repo / "external/bin"
        exe = "hacbrewpack.exe" if IS_WIN else "hacbrewpack"
        if (bindir / exe).is_file():
            env["O2N_HACBREWPACK"] = str(bindir / exe)
        args = ["-I", str(self.repo / "scripts/pack-game.py"), "pack", PROFILE]
        rc = self.runner.run([sys.executable] + args, cwd=str(self.repo), env=env, label="Building NSP title")
        if rc != 0 or not nsp.is_file():
            cands = sorted((self.repo / "build/games").glob("*.nsp"), key=lambda p: p.stat().st_mtime, reverse=True)
            if cands:
                nsp = cands[0]
            else:
                raise RuntimeError("NSP build failed (code %s)." % rc)
        self.nsp_path = nsp
        self.log("NSP: %s (%d bytes)" % (nsp, nsp.stat().st_size))

    def _ensure_linux_uam_xlate(self):
        """Shader tools for Linux or WSL: (uam, xlate) as Linux/WSL paths."""
        repo = self.wsl_repo
        candidates_uam = [
            repo + "/external/uam-src/build/uam",
            repo + "/external/bin/o2n-uam",
        ]
        if self.use_wsl:
            # external/bin/o2n-uam is a Windows PE: do not use it in WSL
            candidates_uam = [repo + "/external/uam-src/build/uam"]
        else:
            # prefer an ELF binary
            candidates_uam = [repo + "/external/uam-src/build/uam", repo + "/external/bin/o2n-uam"]
        uam = None
        for c in candidates_uam:
            if self.use_wsl:
                if self.wsl_test("-f", c):
                    uam = c; break
            else:
                if os.path.isfile(c) and os.access(c, os.X_OK):
                    try:
                        with open(c, "rb") as f:
                            if f.read(4) == b"\x7fELF":
                                uam = c; break
                    except OSError:
                        pass
        if uam is None and (HERE / "payload/bin/o2n-uam-linux").is_file():
            p = wsl_path(HERE / "payload/bin/o2n-uam-linux") if self.use_wsl else str(HERE / "payload/bin/o2n-uam-linux")
            if self.use_wsl and self.wsl_test("-f", p):
                uam = p
            elif not IS_WIN:
                os.chmod(p, 0o755); uam = p
        xlate = None
        xl = repo + "/external/xlate/o2n_xlate.dll"
        if self.use_wsl:
            if self.wsl_test("-f", xl):
                xlate = xl
        else:
            if os.path.isfile(xl):
                xlate = xl
        if xlate is None:
            base = HERE / "payload/xlate-linux"
            p = (wsl_path(base / "o2n_xlate.dll") if self.use_wsl else str(base / "o2n_xlate.dll"))
            if self.use_wsl:
                if self.wsl_test("-f", p):
                    xlate = p
            elif os.path.isfile(p):
                xlate = p
        if not IS_WIN:
            for exe in (uam, os.path.splitext(xlate or "")[0]):
                try:
                    if exe and os.path.isfile(exe):
                        os.chmod(exe, 0o755)
                except OSError:
                    pass
        if not uam or not xlate:
            raise RuntimeError("Shader tools not found (Linux uam / xlate). "
                               "Run 'make shader-tools' in the repository or use the bundled payload.")
        return uam, xlate

    def _shader_tools_native_win(self):
        p = HERE / "payload"
        uam = p / "bin" / "win" / "o2n-uam-win.exe"
        xlate = p / "xlate-win" / "o2n_xlate.dll"
        if not uam.is_file() or not xlate.is_file():
            raise RuntimeError("Windows shader tools missing from the payload (o2n-uam-win.exe / xlate-win).")
        return str(uam), str(xlate)

    def step_extract_shaders(self):
        if (self.packs / "shaders.pack").is_file() and (self.packs / "shaders.pack").stat().st_size > 100000:
            self.log("Shader pack already present: shader extraction not needed.")
            return
        if self.native_win:
            ext = self.work / "extract"
            ext.mkdir(parents=True, exist_ok=True)
            rc = self.runner.run([sys.executable, str(self.repo / "tools/shaders/o2n_shextract.py"),
                                  str(self.exe_dir), str(self.romfs_dir), str(ext)],
                                 cwd=str(self.repo), env=self.native_env(),
                                 label="Extracting shaders from dump")
            exists = (ext / "shaders.tsv").is_file()
        elif self.use_wsl:
            self._init_wsl_paths()
            exists = self.wsl_test("-f", self.wsl_extract + "/shaders.tsv")
        else:
            exists = (self.work / "extract" / "shaders.tsv").is_file()
        if exists:
            self.log("Shader extraction already present, skipping.")
            return
        if not self.romfs_dir.is_dir() or not self.exe_dir.is_dir():
            raise RuntimeError("Incomplete dump for shader extraction.")
        if self.use_wsl or not IS_WIN:
            self._ensure_linux_python(["lz4", "numpy", "backports.zstd"])
        if self.use_wsl:
            script = ('export PATH="$HOME/.local/bin:$PATH"; mkdir -p %s && cd %s && '
                      'python3 tools/shaders/o2n_shextract.py %s %s %s'
                      % (self._wsl_quote(self.wsl_extract), self._wsl_quote(self.wsl_repo),
                         self._wsl_quote(self.wsl_dump + "/updates/%d/exefs" % UPDATE),
                         self._wsl_quote(self.wsl_dump + "/updates/%d/romfs" % UPDATE),
                         self._wsl_quote(self.wsl_extract)))
            rc = self.runner.wsl(script, label="Extracting shaders from dump")
            exists = self.wsl_test("-f", self.wsl_extract + "/shaders.tsv")
        else:
            ext = self.work / "extract"
            ext.mkdir(parents=True, exist_ok=True)
            rc = self.run_linux_py(["tools/shaders/o2n_shextract.py", str(self.exe_dir), str(self.romfs_dir), str(ext)],
                                   label="Extracting shaders from dump")
            exists = (ext / "shaders.tsv").is_file()
        if rc != 0 or not exists:
            raise RuntimeError("Shader extraction failed (code %s)." % rc)

    def step_shaders(self):
        pack = self.packs / "shaders.pack"
        if pack.is_file() and pack.stat().st_size > 100000:
            self.log("Shader pack already present, skipping: %s (%.0f MB)" % (pack, pack.stat().st_size / 1e6))
            return
        self.packs.mkdir(parents=True, exist_ok=True)
        if self.native_win:
            uam, xlate = self._shader_tools_native_win()
            ext = str(self.work / "extract"); wk = str(self.work / "shaders")
            if not os.path.isfile(os.path.join(ext, "shaders.tsv")):
                raise RuntimeError("Shader extraction missing.")
            state = {"last_log": 0.0}
            def parse_w(line):
                m = re.search(r"compiled (\d+) of (\d+)", line)
                if m:
                    self.emit(int(m.group(1)) / max(1, int(m.group(2))),
                              "Shaders: %s / %s" % (m.group(1), m.group(2)))
                    now = time.time()
                    if now - state["last_log"] < 5 and int(m.group(1)) < int(m.group(2)):
                        return None
                    state["last_log"] = now
                return line
            rc = self.runner.run(
                [sys.executable, "-I", str(self.repo / "tools/shaders/o2n_shbuild.py"),
                 "--profile", "games/oot-test", "--pack", str(pack), "--uam", uam, "--xlate", xlate,
                 "-j", str(self.jobs), "--mem-gib", str(self.mem_gib), ext, wk],
                cwd=str(self.repo), env=self.native_env(),
                label="Shader pack (translation + compilation; long and resumable)", parse=parse_w)
            ok = pack.is_file() and pack.stat().st_size > 100000
            if rc != 0 or not ok:
                raise RuntimeError("Shader pack failed (code %s). Run again: compilation resumes where it stopped." % rc)
            return
        uam, xlate = self._ensure_linux_uam_xlate()
        if self.use_wsl:
            self._init_wsl_paths()
            if not self.wsl_test("-f", self.wsl_extract + "/shaders.tsv"):
                raise RuntimeError("Shader extraction missing.")
            args = ["-I", "tools/shaders/o2n_shbuild.py", "--profile", "games/oot-test",
                    "--pack", self.wsl_packs + "/shaders.pack", "--uam", uam, "--xlate", xlate,
                    "-j", str(self.jobs), "--mem-gib", str(self.mem_gib),
                    self.wsl_extract, self.wsl_shader_work]
            state = {"last": 0.0, "frac": 0.0, "last_log": 0.0}
            def parse(line):
                m = re.search(r"compiled (\d+) of (\d+)", line)
                if m:
                    state["frac"] = int(m.group(1)) / max(1, int(m.group(2)))
                    self.emit(state["frac"], "Shaders: %s / %s" % (m.group(1), m.group(2)))
                    now = time.time()
                    if now - state["last_log"] < 5 and int(m.group(1)) < int(m.group(2)):
                        return None
                    state["last_log"] = now
                return line
            rc = self.run_wsl_py(args, label="Shader pack (translation + compilation; long and resumable)", parse=parse)
            ok = self.wsl_test("-f", self.wsl_packs + "/shaders.pack")
        else:
            ext = str(self.work / "extract"); wk = str(self.work / "shaders")
            state = {"last_log": 0.0}
            def parse(line):
                m = re.search(r"compiled (\d+) of (\d+)", line)
                if m:
                    self.emit(int(m.group(1)) / max(1, int(m.group(2))),
                                     "Shaders: %s / %s" % (m.group(1), m.group(2)))
                    now = time.time()
                    if now - state["last_log"] < 5 and int(m.group(1)) < int(m.group(2)):
                        return None
                    state["last_log"] = now
                return line
            rc = self.run_linux_py(["-I", "tools/shaders/o2n_shbuild.py", "--profile", "games/oot-test",
                                    "--pack", str(pack), "--uam", uam, "--xlate", xlate,
                                    "-j", str(self.jobs), "--mem-gib", str(self.mem_gib), ext, wk],
                                   label="Shader pack (translation + compilation; long and resumable)", parse=parse)
            ok = pack.is_file()
        if rc != 0 or not ok:
            raise RuntimeError("Shader pack failed (code %s). Run again: compilation resumes where it stopped." % rc)

    def _find_ffmpeg(self):
        def ok_dir(d):
            if not d:
                return None
            d = Path(d)
            if (d / ("ffmpeg.exe" if IS_WIN else "ffmpeg")).is_file() and (d / ("ffprobe.exe" if IS_WIN else "ffprobe")).is_file():
                return d
            for sub in ("bin",):
                if (d / sub / ("ffmpeg.exe" if IS_WIN else "ffmpeg")).is_file():
                    return d / sub
            return None
        cands = []
        if self.cfg.get("ffmpeg_dir"):
            cands.append(self.cfg["ffmpeg_dir"])
        w = shutil.which("ffmpeg")
        if w:
            cands.append(os.path.dirname(w))
        cands.append(str(HERE / "payload" / "ffmpeg" / "bin"))
        cands.append(str(HERE / "payload" / "bin" / "win"))
        if IS_WIN:
            # location used during the initial build (optional)
            t = Path(tempfile.gettempdir()) / "opencode" / "ffmpeg_dist"
            if t.is_dir():
                for f in t.glob("*/bin/ffmpeg.exe"):
                    cands.append(str(f.parent))
            cands += [r"C:\ffmpeg\bin", r"C:\Program Files\ffmpeg\bin"]
        for c in cands:
            d = ok_dir(c)
            if d:
                return str(d)
        return None

    def step_movies(self):
        pack = self.packs / "movies.pack"
        if pack.is_file() and pack.stat().st_size > 100000:
            self.log("Movie pack already present, skipping: %s (%.0f MB)" % (pack, pack.stat().st_size / 1e6))
            return
        fdir = self._find_ffmpeg()
        if not fdir:
            raise RuntimeError("ffmpeg/ffprobe not found. Install ffmpeg (with libvpx) and add it to PATH, "
                               "or set 'ffmpeg folder' in the options.")
        self.log("ffmpeg: %s" % fdir)
        env = self.native_env() if not IS_WIN or self.native_win else dict(os.environ)
        env["PATH"] = fdir + os.pathsep + env.get("PATH", "")
        work = self.work / "movies"
        work.mkdir(parents=True, exist_ok=True)
        args = ["-I", str(self.repo / "tools/host/o2n_movies.py"), "--max", "1280x720", "--fps", "30",
                str(self.romfs_dir), str(work)]
        rc = self.runner.run([sys.executable] + args, cwd=str(self.repo), env=env, label="Movie pack (VP9 re-encode)")
        out = work / "movies.pack"
        if rc != 0 or not out.is_file():
            raise RuntimeError("Movie pack failed (code %s)." % rc)
        self.packs.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out, pack)
        self.log("movies.pack copied to %s" % pack)

    def _image_ok(self):
        p = self.image_dir
        if not (p / "0").is_file():
            return False
        try:
            with open(p / "0", "rb") as f:
                return f.read(4) == b"\x50\x00\x00\x00"
        except OSError:
            return False

    def step_romfs(self):
        if self._image_ok():
            parts = sorted([x.name for x in self.image_dir.iterdir() if x.is_file() and x.name.isdigit()])
            self.log("RomFS image already present (%d parts), skipping preparation." % len(parts))
            return
        if self.native_win:
            self.log("Native Windows RomFS preparation (textures + models + image): can take several hours.")
            tool = HERE / "payload" / "bin" / "win" / "o2n_romfs_image.exe"
            if not tool.is_file():
                raise RuntimeError("o2n_romfs_image.exe missing from payload.")
            if not self.romfs_dir.is_dir():
                raise RuntimeError("Dump romfs folder not found.")
            work = self.work / "romfs-prep"
            work.mkdir(parents=True, exist_ok=True)
            state = {"last_log": 0.0}
            def parse_n(line):
                m = re.search(r"(\d+)/(\d+) files", line)
                if m:
                    self.emit(int(m.group(1)) / max(1, int(m.group(2))),
                              "RomFS : %s / %s" % (m.group(1), m.group(2)))
                    now = time.time()
                    if now - state["last_log"] < 15:
                        return None
                    state["last_log"] = now
                return line
            cmd = [sys.executable, str(self.repo / "tools/romfs-prep/o2n_romfs_prep.py"), "all",
                   "--profile", "games/oot-test", "--tool", str(tool),
                   str(self.romfs_dir), str(work), str(self.image_dir), "-j", "4"]
            rc = self.runner.run(cmd, cwd=str(self.repo), env=self.native_env(),
                                 label="Prepared RomFS image (texture/model/RSTB diet + image)", parse=parse_n)
            if rc != 0 or not self._image_ok():
                raise RuntimeError("RomFS preparation failed (code %s)." % rc)
            return
        if self.use_wsl:
            self._init_wsl_paths()
            self.log("RomFS preparation in WSL (textures + models + image): can take several hours.")
            self._ensure_linux_gui_deps(need_astc=True, need_numpy=True)
            # image tool
            tool = self.wsl_repo + "/build/host/o2n_romfs_image"
            if not self.wsl_test("-x", tool):
                self.log("Building build/host/o2n_romfs_image in WSL...")
                sc = ('cd %s && mkdir -p build/host && cc -O2 -Iinclude -o build/host/o2n_romfs_image '
                      'tools/host/o2n_romfs_image.c src/common/romfs.c src/common/util.c'
                      % self._wsl_quote(self.wsl_repo))
                rc = self.runner.wsl(sc)
                if rc != 0:
                    raise RuntimeError("Could not build o2n_romfs_image (code %s)." % rc)
            if not self.wsl_test("-d", self.wsl_dump + "/updates/%d/romfs" % UPDATE):
                raise RuntimeError("Dump romfs folder not found.")
            state = {"last_log": 0.0}
            def parse(line):
                m = re.search(r"(\d+)/(\d+) files", line)
                if m:
                    self.emit(int(m.group(1)) / max(1, int(m.group(2))),
                                     "RomFS : %s / %s" % (m.group(1), m.group(2)))
                    now = time.time()
                    if now - state["last_log"] < 15:
                        return None
                    state["last_log"] = now
                return line
            script = ('export PATH="$HOME/.local/bin:$PATH"; mkdir -p %s && cd %s && '
                      'python3 tools/romfs-prep/o2n_romfs_prep.py all --profile games/oot-test %s %s %s -j 4'
                      % (self._wsl_quote(self.wsl_romfs_work), self._wsl_quote(self.wsl_repo),
                         self._wsl_quote(self.wsl_dump + "/updates/%d/romfs" % UPDATE),
                         self._wsl_quote(self.wsl_romfs_work),
                         self._wsl_quote(self.wsl_image)))
            rc = self.runner.wsl(script, label="Prepared RomFS image (texture/model/RSTB diet + image)", parse=parse)
            ok = self.wsl_test("-f", self.wsl_image + "/0")
        else:
            self._ensure_linux_gui_deps(need_astc=True, need_numpy=True)
            tool = self.repo / "build/host/o2n_romfs_image"
            if not (tool.is_file() and os.access(tool, os.X_OK)):
                self.log("Building build/host/o2n_romfs_image...")
                (self.repo / "build/host").mkdir(parents=True, exist_ok=True)
                rc = self.runner.run(["cc", "-O2", "-Iinclude", "-o", str(tool),
                                      "tools/host/o2n_romfs_image.c", "src/common/romfs.c", "src/common/util.c"],
                                     cwd=str(self.repo))
                if rc != 0:
                    raise RuntimeError("Could not build o2n_romfs_image.")
            work = self.work / "romfs-prep"
            work.mkdir(parents=True, exist_ok=True)
            state = {"last_log": 0.0}
            def parse(line):
                m = re.search(r"(\d+)/(\d+) files", line)
                if m:
                    self.emit(int(m.group(1)) / max(1, int(m.group(2))),
                                     "RomFS : %s / %s" % (m.group(1), m.group(2)))
                    now = time.time()
                    if now - state["last_log"] < 15:
                        return None
                    state["last_log"] = now
                return line
            env = self.native_env()
            cmd = [self.native_python(), str(self.repo / "tools/romfs-prep/o2n_romfs_prep.py"), "all",
                   "--profile", "games/oot-test", str(self.romfs_dir), str(work), str(self.image_dir), "-j", "4"]
            rc = self.runner.run(cmd, cwd=str(self.repo), env=env, label="Prepared RomFS image", parse=parse)
            ok = self._image_ok()
        if rc != 0 or not ok:
            raise RuntimeError("RomFS preparation failed (code %s)." % rc)

    def step_gameini(self):
        out_ini = self.out / "game.ini"
        self.out.mkdir(parents=True, exist_ok=True)
        rc = self.run_native_py(self.repo / "scripts/sdftp.py",
                                ["write-ini", PROFILE, str(out_ini)],
                                label="Generating game.ini")
        if rc != 0 or not out_ini.is_file():
            raise RuntimeError("game.ini generation failed (code %s)." % rc)

    def step_main(self):
        src = self.exe_dir / "main"
        if not src.is_file():
            raise RuntimeError("exefs/main not found in dump.")
        digest = sha256_file(src)
        target = self.repo / "build/prepared-exefs" / digest / "main"
        if target.is_file() and target.stat().st_size > 0:
            self.log("Prepared ZBIC main already present: %s" % target)
            return
        self.log("Preparing ZBIC main (standard Switch 1 NSO)...")
        if self.native_win:
            code_n = ("import sys; sys.path.insert(0, %r); import o2n_zbic; "
                      "p = o2n_zbic.prepared_path(%r); print('PREPARED=' + p)"
                      % (str(self.repo / "tools/host"), str(src)))
            rc = self.runner.run([sys.executable, "-c", code_n], cwd=str(self.repo),
                                 env=self.native_env(), label="Preparing main (native Windows)")
        elif self.use_wsl:
            if not self.wsl_ping():
                raise RuntimeError("WSL is required to prepare the ZBIC main.")
            w = wsl_path(self.repo / "tools/host")
            code_w = ("import sys; sys.path.insert(0, %r); import o2n_zbic; "
                      "p = o2n_zbic.prepared_path(%r); print('PREPARED=' + p)"
                      % (w, wsl_path(src)))
            script = "cd %s && python3 -c %s" % (self._wsl_quote(self.wsl_repo), self._wsl_quote(code_w))
            rc = self.runner.wsl(script, label="Preparing main (WSL)")
        else:
            code = ("import sys; sys.path.insert(0, %r); import o2n_zbic; "
                    "p = o2n_zbic.prepared_path(sys.argv[1]); print('PREPARED=' + p)" % str(self.repo / "tools/host"))
            rc = self.runner.run([self.native_python(), "-c", code, str(src)], cwd=str(self.repo),
                                 label="Preparing ZBIC main")
        if rc != 0 or not target.is_file():
            raise RuntimeError("ZBIC main preparation failed (code %s)." % rc)
        self.log("prepared main: %s (%d bytes)" % (target, target.stat().st_size))

    def _target_via(self):
        mode = self.cfg.get("target_mode") or "sd"
        env = dict(os.environ)
        if mode == "sd":
            sd = self.cfg.get("sd_path") or ""
            if not sd or not os.path.isdir(sd):
                raise RuntimeError("SD card not found: %s" % sd)
            return sd, env, "SD card (%s)" % sd
        if mode == "ftp":
            host = (self.cfg.get("ftp_host") or "").strip()
            if not host:
                raise RuntimeError("Switch IP address (FTP) missing.")
            env["O2N_FTP_HOST"] = host
            env["O2N_FTP_PORT"] = str(self.cfg.get("ftp_port") or "5000")
            env["O2N_FTP_USER"] = str(self.cfg.get("ftp_user") or "anonymous")
            env["O2N_FTP_PASS"] = str(self.cfg.get("ftp_pass") or "")
            return "ftp", env, "Switch via FTP (%s:%s)" % (host, env["O2N_FTP_PORT"])
        if mode == "usb":
            if IS_WIN:
                raise RuntimeError("USB/MTP is not available on Windows; use the SD card or FTP.")
            return "usb", env, "Switch via USB/MTP"
        raise RuntimeError("Unknown destination mode: %s" % mode)

    def step_push(self):
        via, env, label = self._target_via()
        self.log("Destination: %s" % label)
        root = "/switch/ounce2nx"
        game = root + "/games/oot-test"
        upd = game + "/updates/%d" % UPDATE
        img_dst = upd + "/romfs.o2n-image"
        clean = bool(self.cfg.get("clean_old", True))
        job = {"repo": str(self.repo), "via": via, "dirs": [game, upd + "/exefs", img_dst],
               "empty_dirs": [upd + "/romfs"], "remove": [], "prune": [], "files": []}
        if clean:
            job["remove"] += [root + "/games/ocarina",
                              root + "/install/Ocarina of Time.nsp",
                              root + "/install/Zelda Ocarina of Time OOT.nsp",
                              root + "/memory-pack.bin",
                              game + "/shaders.mesh", game + "/shaders-warm.txt"]
        # game.ini + packs
        ini = self.out / "game.ini"
        if not ini.is_file():
            raise RuntimeError("game.ini missing: %s" % ini)
        job["files"].append({"src": str(ini), "dst": game + "/game.ini"})
        for name in ("shaders.pack", "shaders.gsfold", "shaders.uam.json", "shaders.fix.pack", "shaders.sbuf"):
            f = self.packs / name
            if f.is_file():
                job["files"].append({"src": str(f), "dst": game + "/" + name})
        if not (self.packs / "shaders.pack").is_file():
            raise RuntimeError("shaders.pack missing: %s" % (self.packs / "shaders.pack"))
        mp = self.packs / "movies.pack"
        if mp.is_file():
            job["files"].append({"src": str(mp), "dst": game + "/movies.pack"})
        # NSP
        nsp = self.nsp_path or (self.repo / "build/games" / EXPECTED_NSP)
        if not Path(nsp).is_file():
            cands = sorted((self.repo / "build/games").glob("*.nsp"), key=lambda p: p.stat().st_mtime, reverse=True)
            if not cands:
                raise RuntimeError("NSP not found in build/games.")
            nsp = cands[0]
        job["files"].append({"src": str(nsp), "dst": root + "/install/" + Path(nsp).name})
        # exefs (prepared main + other dump files)
        digest = sha256_file(self.exe_dir / "main")
        prepared = self.repo / "build/prepared-exefs" / digest / "main"
        if not prepared.is_file():
            raise RuntimeError("prepared main not found: %s" % prepared)
        job["files"].append({"src": str(prepared), "dst": upd + "/exefs/main"})
        for f in sorted(self.exe_dir.iterdir()):
            if f.is_file() and f.name not in ("main", "main.zbic-old"):
                job["files"].append({"src": str(f), "dst": upd + "/exefs/" + f.name})
        # image
        if not self._image_ok():
            raise RuntimeError("RomFS image missing: %s" % self.image_dir)
        parts = sorted([f for f in self.image_dir.iterdir() if f.is_file() and f.name.isdigit()],
                       key=lambda f: int(f.name))
        job["prune"].append({"path": img_dst, "keep": [f.name for f in parts]})
        for f in parts:
            job["files"].append({"src": str(f), "dst": img_dst + "/" + f.name})
        # settings app if built
        settings = self.repo / "build/Ounce2NX.nro"
        if settings.is_file():
            job["files"].append({"src": str(settings), "dst": root + "/Ounce2NX.nro"})
        # write job + run helper
        fd, jp = tempfile.mkstemp(prefix="o2n-auto-job-", suffix=".json")
        os.close(fd)
        Path(jp).write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        total = sum(os.path.getsize(f["src"]) for f in job["files"])
        state = {"frac": 0.0, "error": ""}
        def parse(line):
            if line.startswith("@@PROGRESS "):
                try:
                    _, done, tot = line.split()
                    done, tot = int(done), int(tot)
                    state["frac"] = done / max(1, tot)
                    self.emit(state["frac"], "Copying: %.1f / %.1f GiB" % (done / 2**30, tot / 2**30))
                except ValueError:
                    pass
                return None
            if line.startswith("@@ERROR "):
                state["error"] = line[8:]
                return line
            if line == "@@DONE":
                self.emit(1.0, "Copy complete")
                return "Copy and verification complete."
            return line
        try:
            rc = self.runner.run([self.native_python(), str(HERE / "o2n_auto_push.py"), jp], env=env,
                                 label="Copy to %s" % label, parse=parse)
        finally:
            try:
                os.remove(jp)
            except OSError:
                pass
        if rc != 0:
            raise RuntimeError("Copy to target failed (code %s)%s." % (rc, " : " + state["error"] if state["error"] else ""))
        self.log("Copy complete and verified (%.1f GiB)." % (total / 2**30))

    def run_all(self):
        steps = [
            ("Environment check", self.step_check_env),
            ("NUP extraction", self.step_extract_nup),
            ("Dump check", self.step_check_dump),
            ("Repository configuration", self.step_config_fork),
            ("Runtime + NSP", self.step_runtime_nsp),
            ("Shader extraction", self.step_extract_shaders),
            ("Shader pack", self.step_shaders),
            ("Movie pack", self.step_movies),
            ("Image RomFS", self.step_romfs),
            ("game.ini", self.step_gameini),
            ("ZBIC main preparation", self.step_main),
            ("Copy to SD card/Switch", self.step_push),
        ]
        n = len(steps)
        for i, (name, fn) in enumerate(steps):
            if self.runner.stop:
                raise Cancelled()
            self._step_base = i / n
            self._step_span = 1.0 / n
            self.ui_progress(i / n, name)
            self.log("\n--- [%d/%d] %s ---" % (i + 1, n, name))
            fn()
            self.ui_progress((i + 1) / n, name + " : OK")
        self.log("\n=== DONE: everything is ready on the target ===")


# ----------------------------------------------------------------------------- CLI / environment
def env_report(cfg):
    lines = ["=== Environment check ===",
             "OS: %s %s | Python %s" % (platform.system(), platform.release(), platform.python_version())]
    for label, key in (("NUP", "nup"), ("prod.keys", "keys"),
                       ("Output folder", "out_dir"), ("Dump folder", "dump_dir")):
        v = cfg.get(key) or ""
        ok = os.path.exists(v) if v else False
        lines.append("%-18s: %s %s" % (label, v or "(not set)", "OK" if ok else "MISSING"))
    repo = Path(cfg["repo"]) if cfg.get("repo") else None
    prof = repo / PROFILE / "profile.ini" if repo else None
    lines.append("Bundled repo      : %s" % ("OK" if prof and prof.is_file() else "MISSING"))
    if prof and prof.is_file():
        lines.append("oot-test profile  : OK")
        r = repo / "build/o2n-game.nso"
        lines.append("Runtime NSO       : %s" % ("OK" if r.is_file() else "to build/copy"))
        nsp = repo / "build/games" / EXPECTED_NSP
        lines.append("NSP               : %s" % ("OK" if nsp.is_file() else "to build"))
        if IS_WIN:
            for label, rel in (("o2n-uam", "bin/win/o2n-uam-win.exe"),
                               ("o2n_xlate.dll", "xlate-win/o2n_xlate.dll"),
                               ("o2n_romfs_image", "bin/win/o2n_romfs_image.exe")):
                lines.append("%-18s: %s" % (label, "OK" if (HERE / "payload" / rel).is_file() else "missing"))
        else:
            for label, path in (("o2n-uam", HERE / "payload/bin/o2n-uam-linux"),
                                ("o2n_xlate.dll", HERE / "payload/xlate-linux/o2n_xlate.dll"),
                                ("o2n_romfs_image", repo / "build/host/o2n_romfs_image")):
                lines.append("%-18s: %s" % (label, "OK" if path.is_file() else "missing"))
    out = Path(cfg.get("out_dir") or ".")
    lines.append("shaders.pack      : %s" % ("OK" if (out / "packs/shaders.pack").is_file() else "to build"))
    lines.append("movies.pack       : %s" % ("OK" if (out / "packs/movies.pack").is_file() else "to build"))
    dump = Path(cfg.get("dump_dir") or (out / "dump"))
    img = dump / "updates" / str(UPDATE) / "romfs.o2n-image" / "0"
    lines.append("image RomFS       : %s" % ("OK" if img.is_file() else "to build"))
    if IS_WIN:
        p = HERE / "payload"
        need = ["python-win/python.exe", "runtime/o2n-game.nso", "bin/win/o2n-uam-win.exe",
                "bin/win/libzstd.dll", "bin/win/zbic.dll", "bin/win/texconv.exe",
                "bin/win/astcenc.exe", "bin/win/o2n_romfs_image.exe",
                "bin/win/ffmpeg.exe", "bin/win/ffprobe.exe",
                "bin/win/hacbrewpack.exe", "bin/win/nacptool.exe", "bin/win/npdmtool.exe",
                "xlate-win/o2n_xlate.dll", "xlate-win/o2n_xlate.exe"]
        missing = [x for x in need if not (p / x).is_file()]
        lines.append("Native Windows payload (no WSL): %s" % ("COMPLETE" if not missing else "incomplete: " + ", ".join(missing)))
        if (p / "python-win/python.exe").is_file():
            try:
                r = subprocess.run([str(p / "python-win/python.exe"), "-I", "-c",
                                    "import sys,tkinter,numpy,lz4,compression.zstd; print('Bundled Python OK', sys.version.split()[0], 'numpy', numpy.__version__)"],
                                   capture_output=True, text=True, timeout=20)
                lines.append("Bundled Python   : " + (r.stdout.strip() or r.stderr.strip()))
            except Exception as e:
                lines.append("Bundled Python   : error (%s)" % e)
        try:
            r = subprocess.run(["wsl.exe", "-d", cfg.get("wsl_distro") or "Ubuntu", "--", "bash", "-lc",
                                'python3 --version 2>&1'], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=15)
            lines.append("WSL (fallback)   : " + (r.stdout.strip() or "unavailable"))
        except Exception:
            lines.append("WSL (fallback)   : unavailable (not needed if payload is complete)")
    else:
        lines.append("ffmpeg            : %s" % (shutil.which("ffmpeg") or "missing"))
        lines.append("astcenc           : %s" % (shutil.which("astcenc") or "missing"))
    lines.append("Removable targets : %s" % (", ".join("%s (%s)" % x for x in detect_removable()) or "none detected"))
    return "\n".join(lines)


def run_cli(cfg, check_only=False):
    if check_only:
        print(env_report(cfg))
        return 0
    def log(s):
        print(s, flush=True)
    def prog(frac, text):
        pass
    r = Runner(cfg.get("wsl_distro") or "Ubuntu")
    p = Pipeline(cfg, r, log, prog)
    try:
        p.run_all()
        return 0
    except Cancelled:
        print("Stopped.", flush=True); return 130
    except Exception as e:
        print("ERROR: %s" % e, flush=True); return 1


# ----------------------------------------------------------------------------- GUI
def launch_gui():
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
    except Exception as e:
        print("Tkinter unavailable (%s). Use --cli." % e, file=sys.stderr)
        print(env_report(load_config()))
        return 2
    cfg = load_config()
    root = tk.Tk()
    root.title("%s %s - Zelda Ocarina of Time (Switch 2 -> Switch 1)" % (APP_NAME, APP_VERSION))
    root.geometry("1020x760")
    root.minsize(900, 640)
    style = ttk.Style(root)
    try:
        style.theme_use("vista" if IS_WIN else "clam")
    except Exception:
        pass

    v_nup = tk.StringVar(value=cfg["nup"])
    v_keys = tk.StringVar(value=cfg["keys"])
    v_out = tk.StringVar(value=cfg["out_dir"])
    v_dump = tk.StringVar(value=cfg["dump_dir"])
    v_mode = tk.StringVar(value=cfg.get("target_mode") or "sd")
    v_sd = tk.StringVar(value=cfg.get("sd_path") or "")
    v_ftp_host = tk.StringVar(value=cfg.get("ftp_host") or "")
    v_ftp_port = tk.StringVar(value=str(cfg.get("ftp_port") or "5000"))
    v_ftp_user = tk.StringVar(value=cfg.get("ftp_user") or "anonymous")
    v_ftp_pass = tk.StringVar(value=cfg.get("ftp_pass") or "")
    v_clean = tk.BooleanVar(value=bool(cfg.get("clean_old", True)))
    v_ffmpeg = tk.StringVar(value=cfg.get("ffmpeg_dir") or "")
    v_jobs = tk.StringVar(value=str(cfg.get("jobs") or 6))
    v_mem = tk.StringVar(value=str(cfg.get("mem_gib") or 6))

    # --- form
    frm = ttk.Frame(root, padding=8); frm.pack(fill="x")
    def row(parent, r, label, var, browse=None, extra=None, width=70):
        ttk.Label(parent, text=label).grid(row=r, column=0, sticky="w", padx=(0, 6), pady=2)
        e = ttk.Entry(parent, textvariable=var, width=width)
        e.grid(row=r, column=1, sticky="ew", pady=2)
        col = 2
        if browse:
            ttk.Button(parent, text="Browse...", command=lambda: browse(var)).grid(row=r, column=col, padx=(4, 0), pady=2)
            col += 1
        if extra:
            extra(parent, r, col)
            col += 1
        return e
    def pick_open(title, var, types=None):
        p = filedialog.askopenfilename(title=title, initialdir=str(Path(var.get()).parent) if var.get() else None,
                                       filetypes=types or [("All files", "*.*")])
        if p: var.set(p)
    def pick_dir(title, var):
        p = filedialog.askdirectory(title=title, initialdir=var.get() or None)
        if p: var.set(p)
    frm.columnconfigure(1, weight=1)
    ttk.Label(frm, text="Inputs", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 2))
    row(frm, 1, ".nup file", v_nup, lambda v: pick_open("Choose .nup file", v, [("NUP", "*.nup"), ("All files", "*.*")]))
    row(frm, 2, "prod.keys", v_keys, lambda v: pick_open("Choose prod.keys", v, [("keys", "prod.keys *.keys"), ("All files", "*.*")]))
    row(frm, 3, "Output folder", v_out, lambda v: pick_dir("Output folder (outside repository)", v))
    row(frm, 4, "Extracted dump folder", v_dump, lambda v: pick_dir("Dump folder (will contain updates/131072)", v))

    # --- destination
    dest = ttk.LabelFrame(root, text="Destination (SD card or Switch)", padding=8)
    dest.pack(fill="x", padx=8, pady=(4, 4))
    dest.columnconfigure(2, weight=1)
    rb_sd = ttk.Radiobutton(dest, text="SD card (card reader):", variable=v_mode, value="sd")
    rb_sd.grid(row=0, column=0, sticky="w", pady=2)
    cb_sd = ttk.Combobox(dest, textvariable=v_sd, width=18)
    cb_sd.grid(row=0, column=1, sticky="w", padx=4)
    def refresh_sd():
        rem = detect_removable()
        vals = [r[0] for r in rem]
        cb_sd["values"] = vals
        if vals and (not v_sd.get() or v_sd.get() not in vals):
            v_sd.set(vals[0])
        return rem
    def browse_sd():
        p = filedialog.askdirectory(title="SD card root")
        if p: v_sd.set(p)
    ttk.Button(dest, text="Refresh", command=refresh_sd).grid(row=0, column=2, sticky="w")
    ttk.Button(dest, text="Browse...", command=browse_sd).grid(row=0, column=3, sticky="w", padx=4)
    try:
        rem = detect_removable()
        cb_sd["values"] = [r[0] for r in rem]
    except Exception:
        pass
    rb_ftp = ttk.Radiobutton(dest, text="Switch over FTP (Wi-Fi):", variable=v_mode, value="ftp")
    rb_ftp.grid(row=1, column=0, sticky="w", pady=2)
    ftpf = ttk.Frame(dest); ftpf.grid(row=1, column=1, columnspan=4, sticky="w")
    ttk.Label(ftpf, text="IP").pack(side="left")
    ttk.Entry(ftpf, textvariable=v_ftp_host, width=16).pack(side="left", padx=(2, 8))
    ttk.Label(ftpf, text="Port").pack(side="left")
    ttk.Entry(ftpf, textvariable=v_ftp_port, width=6).pack(side="left", padx=(2, 8))
    ttk.Label(ftpf, text="User").pack(side="left")
    ttk.Entry(ftpf, textvariable=v_ftp_user, width=10).pack(side="left", padx=(2, 8))
    ttk.Label(ftpf, text="Password").pack(side="left")
    ttk.Entry(ftpf, textvariable=v_ftp_pass, width=10, show="*").pack(side="left", padx=(2, 0))
    rb_usb = ttk.Radiobutton(dest, text="Switch over USB/MTP (Linux only, gio/gvfs-mtp required)", variable=v_mode, value="usb")
    rb_usb.grid(row=2, column=0, columnspan=4, sticky="w", pady=2)
    ttk.Checkbutton(dest, text="Clean/replace incompatible legacy Ounce2NX files (games/ocarina, old NSPs, memory-pack.bin)",
                    variable=v_clean).grid(row=3, column=0, columnspan=4, sticky="w", pady=(6, 0))

    # --- advanced
    adv = ttk.LabelFrame(root, text="Advanced options", padding=6)
    adv.pack(fill="x", padx=8, pady=(0, 4))
    ttk.Label(adv, text="ffmpeg folder (optional)").grid(row=0, column=0, sticky="w")
    ttk.Entry(adv, textvariable=v_ffmpeg, width=50).grid(row=0, column=1, sticky="ew", padx=4)
    ttk.Button(adv, text="Browse...", command=lambda: pick_dir("Folder containing ffmpeg/ffprobe", v_ffmpeg)).grid(row=0, column=2)
    ttk.Label(adv, text="Shader jobs").grid(row=0, column=3, padx=(12, 2))
    ttk.Entry(adv, textvariable=v_jobs, width=4).grid(row=0, column=4)
    ttk.Label(adv, text="Memory (GiB)").grid(row=0, column=5, padx=(8, 2))
    ttk.Entry(adv, textvariable=v_mem, width=4).grid(row=0, column=6)
    adv.columnconfigure(1, weight=1)

    # --- buttons + progress
    ctl = ttk.Frame(root, padding=(8, 4)); ctl.pack(fill="x")
    b_start = ttk.Button(ctl, text="▶  Run all")
    b_start.pack(side="left")
    b_stop = ttk.Button(ctl, text="■  Stop", state="disabled")
    b_stop.pack(side="left", padx=6)
    b_check = ttk.Button(ctl, text="Check environment")
    b_check.pack(side="left", padx=6)
    b_save = ttk.Button(ctl, text="Save settings")
    b_save.pack(side="left", padx=6)
    v_status = tk.StringVar(value="Ready.")
    ttk.Label(ctl, textvariable=v_status).pack(side="right")
    pb = ttk.Progressbar(root, mode="determinate", maximum=1000)
    pb.pack(fill="x", padx=8, pady=(0, 6))

    logf = ttk.Frame(root, padding=(8, 0, 8, 8)); logf.pack(fill="both", expand=True)
    logtxt = tk.Text(logf, wrap="word", state="disabled", font=("Consolas" if IS_WIN else "Monospace", 9))
    scr = ttk.Scrollbar(logf, orient="vertical", command=logtxt.yview)
    logtxt.configure(yscrollcommand=scr.set)
    logtxt.pack(side="left", fill="both", expand=True); scr.pack(side="right", fill="y")

    q = queue.Queue()
    runner = {"r": None}
    def ui_log(s):
        q.put(("log", s))
    def ui_prog(frac, text):
        q.put(("prog", (frac, text)))
    def poll():
        try:
            while True:
                kind, val = q.get_nowait()
                if kind == "log":
                    logtxt.configure(state="normal")
                    logtxt.insert("end", val + "\n")
                    # limit the size
                    try:
                        if int(logtxt.index("end-1c").split(".")[0]) > 3500:
                            logtxt.delete("1.0", "500.0")
                    except Exception:
                        pass
                    logtxt.see("end")
                    logtxt.configure(state="disabled")
                elif kind == "prog":
                    frac, text = val
                    if frac is not None:
                        pb["value"] = max(0, min(1000, int(frac * 1000)))
                    if text:
                        v_status.set(text)
                elif kind == "done":
                    b_start.configure(state="normal"); b_stop.configure(state="disabled")
                    runner["r"] = None
                elif kind == "error":
                    v_status.set("Error - see log")
                    messagebox.showerror(APP_NAME, str(val))
        except queue.Empty:
            pass
        root.after(120, poll)
    root.after(120, poll)

    def collect():
        c = dict(cfg)
        c.update({
            "nup": v_nup.get().strip(), "keys": v_keys.get().strip(), "repo": str(BUNDLED_REPO),
            "out_dir": v_out.get().strip(), "dump_dir": v_dump.get().strip(),
            "target_mode": v_mode.get(), "sd_path": v_sd.get().strip(),
            "ftp_host": v_ftp_host.get().strip(), "ftp_port": v_ftp_port.get().strip(),
            "ftp_user": v_ftp_user.get().strip(), "ftp_pass": v_ftp_pass.get(),
            "clean_old": bool(v_clean.get()), "ffmpeg_dir": v_ffmpeg.get().strip(),
            "jobs": int(v_jobs.get() or 6), "mem_gib": int(v_mem.get() or 6),
        })
        return c
    def do_save():
        save_config(collect()); ui_log("Settings saved to %s" % config_file())
    def do_check():
        c = collect()
        logtxt.configure(state="normal"); logtxt.insert("end", env_report(c) + "\n"); logtxt.see("end"); logtxt.configure(state="disabled")

    def worker(c):
        r = Runner(c.get("wsl_distro") or "Ubuntu")
        runner["r"] = r
        pl = Pipeline(c, r, ui_log, ui_prog)
        try:
            pl.run_all()
            q.put(("prog", (1.0, "Done")))
            ui_log("Completed successfully.")
        except Cancelled:
            ui_log("Stopped by user.")
            q.put(("prog", (None, "Stopped")))
        except Exception as e:
            ui_log("ERROR: %s" % e)
            q.put(("error", str(e)))
        finally:
            q.put(("done", None))

    def do_start():
        try:
            c = collect()
        except ValueError as e:
            messagebox.showerror(APP_NAME, "Invalid value: %s" % e); return
        if not (Path(c["repo"]) / "games" / "oot-test" / "profile.ini").is_file():
            messagebox.showerror(APP_NAME, "Bundled OOTR2NX repository is missing from payload."); return
        save_config(c)
        if c.get("clean_old"):
            if not messagebox.askyesno(APP_NAME, "Cleaning will remove incompatible legacy Ounce2NX files on the target "
                                                    "(games/ocarina, old NSPs, memory-pack.bin, "
                                                    "oot-test romfs folder contents) and replace the game's files. "
                                                    "Continue?"):
                return
        logtxt.configure(state="normal"); logtxt.delete("1.0", "end"); logtxt.configure(state="disabled")
        pb["value"] = 0
        b_start.configure(state="disabled"); b_stop.configure(state="normal")
        v_status.set("Starting...")
        threading.Thread(target=worker, args=(c,), daemon=True).start()
    def do_stop():
        r = runner.get("r")
        if r:
            r.cancel(); v_status.set("Stopping...")
    b_start.configure(command=do_start)
    b_stop.configure(command=do_stop)
    b_check.configure(command=do_check)
    b_save.configure(command=do_save)
    root.mainloop()
    return 0


# ----------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description="OOTR2NX - Zelda OOT (NUP -> SD card/Switch)")
    ap.add_argument("--cli", action="store_true", help="run without GUI")
    ap.add_argument("--gui", action="store_true", help="force the GUI")
    ap.add_argument("--check-env", action="store_true", help="show environment status")
    ap.add_argument("--nup"); ap.add_argument("--keys"); ap.add_argument("--repo")
    ap.add_argument("--out", dest="out_dir"); ap.add_argument("--dump", dest="dump_dir")
    ap.add_argument("--sd", dest="sd_path")
    ap.add_argument("--mode", dest="target_mode", choices=["sd", "ftp", "usb"])
    ap.add_argument("--ftp-host", dest="ftp_host"); ap.add_argument("--ftp-port", dest="ftp_port")
    ap.add_argument("--ftp-user", dest="ftp_user"); ap.add_argument("--ftp-pass", dest="ftp_pass")
    ap.add_argument("--clean", dest="clean_old", action="store_true", default=None)
    ap.add_argument("--no-clean", dest="clean_old", action="store_false")
    ap.add_argument("--ffmpeg", dest="ffmpeg_dir")
    ap.add_argument("--jobs", type=int); ap.add_argument("--mem-gib", type=int, dest="mem_gib")
    ap.add_argument("--wsl-distro", dest="wsl_distro")
    ap.add_argument("--save-config", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config()
    for k in ("nup", "keys", "repo", "out_dir", "dump_dir", "sd_path", "target_mode",
              "ftp_host", "ftp_port", "ftp_user", "ftp_pass", "ffmpeg_dir", "jobs", "mem_gib",
              "wsl_distro", "clean_old"):
        v = getattr(a, k, None)
        if v is not None:
            cfg[k] = v
    if a.save_config:
        save_config(cfg)
    if a.check_env:
        print(env_report(cfg)); return 0
    if a.cli:
        return run_cli(cfg)
    if a.gui:
        return launch_gui()
    # default: GUI if possible, otherwise CLI
    try:
        import tkinter  # noqa
        return launch_gui()
    except Exception:
        return run_cli(cfg)


if __name__ == "__main__":
    sys.exit(main())

