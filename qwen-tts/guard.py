"""Limits so a Qwen3-TTS run never takes this Mac down.

Call guard.enter(texts) BEFORE importing torch. Measured on this M2 (24 GB) on 17 Dec 2026: 8.5 GB once the
model is loaded, 11.5 GB at the peak of a 17 s line, i.e. half of the machine. So:

  1. one run at a time, machine-wide: a second run waits for the first (QWEN_WAIT_MIN, 45 min), then gives up;
  2. it starts only with enough free memory (QWEN_MIN_MEM_START, 45 % free), waiting up to 10 min for it;
  3. a watchdog stops the run if free memory falls under QWEN_MIN_MEM_RUN (10 %) twice in a row;
  4. the GPU allocator is capped at about 13 GB: past that the run fails with an error instead of swapping;
  5. it refuses to start under QWEN_MIN_DISK_GB (5 GB) of free disk, or on battery under 25 %;
  6. a line is at most QWEN_MAX_CHARS (500) characters, a job at most QWEN_MAX_ITEMS (120) lines: longer lines
     use more memory, split them;
  7. the whole run is stopped after QWEN_TIMEOUT_MIN (60) minutes;
  8. low priority (nice 10) and 4 CPU threads, so the rest of the Mac stays usable.

QWEN_FORCE=1 skips the memory, disk and battery refusals (never the queue, the cap, the watchdog or the timeout).
Exit codes: 75 = refused or stopped by a limit (try again later), other = a real error.
"""
import ctypes
import ctypes.util
import fcntl
import os
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MAC = sys.platform == "darwin"
FORCE = os.environ.get("QWEN_FORCE") == "1"


def _num(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


MIN_DISK_GB = _num("QWEN_MIN_DISK_GB", 5)
MIN_MEM_START = _num("QWEN_MIN_MEM_START", 45)
MIN_MEM_RUN = _num("QWEN_MIN_MEM_RUN", 10)
MAX_CHARS = int(_num("QWEN_MAX_CHARS", 500))
MAX_ITEMS = int(_num("QWEN_MAX_ITEMS", 120))
TIMEOUT_MIN = _num("QWEN_TIMEOUT_MIN", 60)
WAIT_MIN = _num("QWEN_WAIT_MIN", 45)
MEM_WAIT_MIN = _num("QWEN_MEM_WAIT_MIN", 10)
_lock = None  # kept open for the life of the process


def _same_stream():
    try:
        a, b = os.fstat(1), os.fstat(2)
        return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)
    except OSError:
        return False


def _say(msg, stop=False):
    """On stdout, which callers show live; a stop also goes to stderr when that is another stream (voice.mjs
    prints the script's stderr when it fails)."""
    same = _same_stream()
    try:
        print(f"qwen guard: {msg}", flush=True)
    except (BrokenPipeError, OSError, ValueError):
        same = False  # stdout is gone: the reason still goes to stderr
    if stop and not same:
        try:
            print(f"qwen guard: {msg}", file=sys.stderr, flush=True)
        except (BrokenPipeError, OSError, ValueError):
            pass


def _stop(msg):
    try:
        _say(msg, stop=True)
    except BaseException:  # noqa: BLE001 - a closed stdout must not change the exit
        pass
    sys.exit(75)


def _kill(msg):
    """The exit is unconditional: a closed stdout (BrokenPipeError) must never end the watchdog instead of the run."""
    try:
        _say(msg, stop=True)
    except BaseException:  # noqa: BLE001
        pass
    finally:
        os._exit(75)


_libc = None


def mem_free_pct():
    """macOS's own free-memory level, 0-100 (what Activity Monitor's pressure graph follows), read in-process
    (no fork, no PATH lookup: both can fail exactly when memory is short). None if it cannot be read."""
    global _libc
    if not MAC:
        return None
    try:
        if _libc is None:
            _libc = ctypes.CDLL(ctypes.util.find_library("c") or "/usr/lib/libSystem.B.dylib", use_errno=True)
        val, size = ctypes.c_int(0), ctypes.c_size_t(ctypes.sizeof(ctypes.c_int))
        if _libc.sysctlbyname(b"kern.memorystatus_level", ctypes.byref(val), ctypes.byref(size), None, ctypes.c_size_t(0)) != 0:
            return None
        return int(val.value) if 0 <= val.value <= 100 else None
    except Exception:  # noqa: BLE001 - an unreadable level is handled by the callers, never ignored
        return None


def _battery():
    """(percent, on_battery) or None."""
    try:
        out = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"(\d+)%", out)
    return (int(m.group(1)), "Battery Power" in out) if m else None


def _queue():
    global _lock
    _lock = open(os.path.join(HERE, ".run.lock"), "w")
    t0 = time.time()
    told = False
    while True:
        try:
            fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            if time.time() - t0 > WAIT_MIN * 60:
                _stop(f"another Qwen run still holds the machine after {WAIT_MIN:.0f} min; try again later")
            if not told:
                _say("another Qwen run is going on this Mac; waiting for it to finish (one at a time)")
                told = True
            time.sleep(5)
    _lock.write(str(os.getpid()))
    _lock.flush()


def _watchdog(deadline):
    """Runs beside the generation, also while the main thread is inside a long native call (where a signal
    handler would not run): stops the run on low memory, on an unreadable memory level, or past the deadline."""
    low = blind = 0
    while True:
        time.sleep(3)
        if time.time() > deadline:
            _kill(f"run stopped after {TIMEOUT_MIN:.0f} min (QWEN_TIMEOUT_MIN)")
        if not MAC:
            continue
        pct = mem_free_pct()
        if pct is None:
            blind += 1
            if blind >= 5:
                _kill("the free-memory level cannot be read any more: run stopped rather than run blind")
            continue
        blind = 0
        low = low + 1 if pct < MIN_MEM_RUN else 0
        if low >= 2:
            _kill(f"free memory fell to {pct} % (limit {MIN_MEM_RUN:.0f} %): run stopped to keep the Mac alive")


def enter(texts):
    """Check the job, queue behind any other run, check the machine, then arm the cap, the watchdog and the timeout."""
    texts = list(texts)
    if len(texts) > MAX_ITEMS:
        _stop(f"{len(texts)} lines in one job (limit {MAX_ITEMS}): split the job")
    for t in texts:
        if len(t) > MAX_CHARS:
            _stop(f"a line has {len(t)} characters (limit {MAX_CHARS}): split it into sentences. It starts: {t[:60]!r}")

    try:
        os.nice(10)
    except OSError:
        pass
    # the cap must be in the environment before torch is imported; low must stay under high
    # set, not defaulted: an inherited value (PyTorch's own error suggests 0.0 = no limit) must not lift the cap
    os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = "0.7"
    os.environ["PYTORCH_MPS_LOW_WATERMARK_RATIO"] = "0.6"
    os.environ.setdefault("OMP_NUM_THREADS", "4")

    _queue()

    free_gb = shutil.disk_usage(os.path.expanduser("~")).free / 1e9
    if free_gb < MIN_DISK_GB and not FORCE:
        _stop(f"only {free_gb:.1f} GB of disk free (limit {MIN_DISK_GB:.0f} GB): free some space first")
    if MAC and not FORCE:
        batt = _battery()
        if batt and batt[1] and batt[0] < 25:
            _stop(f"on battery at {batt[0]} % (limit 25 %): plug the Mac in")
        t0 = time.time()
        told = False
        while True:
            pct = mem_free_pct()
            if pct is None:
                _stop("the free-memory level cannot be read: not starting blind")
            if pct >= MIN_MEM_START:
                break
            if time.time() - t0 > MEM_WAIT_MIN * 60:
                _stop(f"only {pct} % of memory free (need {MIN_MEM_START:.0f} %; a run takes about 11.5 GB): close some apps and try again")
            if not told:
                _say(f"only {pct} % of memory free (need {MIN_MEM_START:.0f} %); waiting up to {MEM_WAIT_MIN:.0f} min")
                told = True
            time.sleep(10)

    # the deadline is enforced by the watchdog thread; a signal handler would wait for the main thread to
    # come back from a native call, which a hung one never does
    threading.Thread(target=_watchdog, args=(time.time() + TIMEOUT_MIN * 60,), daemon=True).start()


def after_item():
    """Give the GPU memory of the last line back before the next one."""
    try:
        import torch

        if torch.backends.mps.is_available():
            torch.mps.empty_cache()
    except Exception:  # noqa: BLE001 - never fail a run on cleanup
        pass
