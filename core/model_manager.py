"""
core/model_manager.py — Model lifecycle: install detection, download, delete.
"""
import os
import re
import sys
import shutil
import threading
import gc
from typing import Optional, Callable
from .logger import log

HF_CACHE = os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub")

# VRAM required (GB) per model
VRAM_REQ: dict[str, float] = {
    "tiny":     0.5,
    "base":     0.8,
    "small":    2.0,
    "medium":   5.0,
    "large-v3": 10.0,
}


def is_installed(key: str) -> bool:
    try:
        path = os.path.join(HF_CACHE,
                            f"models--Systran--faster-whisper-{key}", "snapshots")
        return os.path.isdir(path) and any(e.is_dir() for e in os.scandir(path))
    except Exception:
        return False


def get_disk_size_mb(key: str) -> float:
    folder = os.path.join(HF_CACHE, f"models--Systran--faster-whisper-{key}")
    if not os.path.isdir(folder):
        return 0.0
    total = 0
    for dp, _, fns in os.walk(folder):
        for fn in fns:
            try:
                total += os.path.getsize(os.path.join(dp, fn))
            except OSError:
                pass
    return total / (1024 * 1024)


def vram_required_gb(key: str) -> float:
    return VRAM_REQ.get(key, 0.0)


def delete_model(key: str) -> tuple[bool, str]:
    folder = os.path.join(HF_CACHE, f"models--Systran--faster-whisper-{key}")
    if os.path.isdir(folder):
        try:
            # Force GC to release any dangling file handles from ctranslate2
            gc.collect()
            shutil.rmtree(folder)
            log.info(f"Deleted model cache: {key}")
            return True, ""
        except Exception as e:
            log.error(f"Failed to delete model {key}: {e}")
            return False, str(e)
    return False, "Not installed"


# ── Download Manager ──────────────────────────────────────────────────────────

class _DLState:
    __slots__ = ("percent", "speed", "done", "error")

    def __init__(self):
        self.percent: int         = 0
        self.speed:   str         = ""
        self.done:    bool        = False
        self.error:   Optional[str] = None


class ModelDownloadManager:
    def __init__(self):
        self._states: dict[str, _DLState] = {}

    def is_active(self, key: str) -> bool:
        s = self._states.get(key)
        return s is not None and not s.done

    def get_state(self, key: str) -> Optional[_DLState]:
        return self._states.get(key)

    def start(self, key: str,
              progress_cb: Optional[Callable[[int, str], None]] = None,
              done_cb:     Optional[Callable[[Optional[str]], None]] = None):
        if self.is_active(key):
            return
        state = _DLState()
        self._states[key] = state

        def _run():
            class _Redir:
                def __init__(r):
                    r._orig = sys.stderr
                def write(r, buf):
                    pct = re.search(r'(\d+)%', buf)
                    spd = re.search(r'([\d.]+\s*[KMGT]?B/s)', buf)
                    if pct:
                        state.percent = int(pct.group(1))
                    if spd:
                        state.speed = spd.group(1)
                    if (pct or spd) and progress_cb:
                        progress_cb(state.percent, state.speed)
                    r._orig.write(buf)
                def flush(r):
                    r._orig.flush()

            redir = _Redir()
            sys.stderr = redir
            try:
                from faster_whisper import WhisperModel
                m = WhisperModel(key, device="cpu", compute_type="int8")
                del m
                gc.collect()
                state.percent = 100
                state.done    = True
                log.info(f"Model '{key}' downloaded.")
                if done_cb:
                    done_cb(None)
            except Exception as exc:
                state.done  = True
                state.error = str(exc)
                log.error(f"Model download failed ({key}): {exc}")
                if done_cb:
                    done_cb(str(exc))
            finally:
                sys.stderr = redir._orig

        threading.Thread(target=_run, daemon=True).start()


model_download_manager = ModelDownloadManager()
