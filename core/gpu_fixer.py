"""
core/gpu_fixer.py — Automated downloading and extraction of NVIDIA CUDA DLLs for ctranslate2.
"""
import os
import sys
import json
import zipfile
import threading
import urllib.request
import tempfile
from typing import Callable
from .logger import log

def get_wheel_url(pkg_name: str) -> str:
    """Fetch the latest win_amd64 wheel URL for a given PyPI package."""
    req = urllib.request.Request(f'https://pypi.org/pypi/{pkg_name}/json')
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read())
    
    version = data['info']['version']
    for release in data['releases'][version]:
        if 'win_amd64' in release['filename']:
            return release['url']
    raise RuntimeError(f"Could not find win_amd64 wheel for {pkg_name}")

def _download_and_extract(url: str, extract_dir: str, progress_cb: Callable[[int, str], None], step_name: str):
    """Downloads a wheel and extracts its .dll files to extract_dir."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".whl") as tmp:
        tmp_name = tmp.name
        
    try:
        with urllib.request.urlopen(url) as response:
            total_length = response.getheader('content-length')
            if total_length is None:
                total_size = 0
            else:
                total_size = int(total_length)
                
            downloaded = 0
            chunk_size = 8192
            
            with open(tmp_name, 'wb') as out_file:
                while True:
                    buffer = response.read(chunk_size)
                    if not buffer:
                        break
                    downloaded += len(buffer)
                    out_file.write(buffer)
                    
                    if total_size > 0:
                        percent = int(downloaded * 100 / total_size)
                        progress_cb(percent, f"{step_name}...")
                        
        progress_cb(100, f"Extracting {step_name}...")
        
        # Extract DLLs directly into the target directory
        with zipfile.ZipFile(tmp_name, 'r') as zf:
            for file_info in zf.infolist():
                if file_info.filename.endswith('.dll'):
                    # Strip paths, just write the DLL directly to the extract_dir
                    source = zf.open(file_info)
                    target_path = os.path.join(extract_dir, os.path.basename(file_info.filename))
                    try:
                        with open(target_path, "wb") as target:
                            import shutil
                            shutil.copyfileobj(source, target)
                        log.info(f"Extracted DLL: {os.path.basename(target_path)}")
                    except Exception as e:
                        log.error(f"Failed to extract {file_info.filename}: {e}")
    finally:
        try:
            os.remove(tmp_name)
        except OSError:
            pass

def fix_gpu(progress_cb: Callable[[int, str], None], done_cb: Callable[[str|None], None]):
    """Background thread to download cublas and cudnn wheels and extract DLLs."""
    def _run():
        try:
            # Determine target directory
            if getattr(sys, 'frozen', False):
                # If running as PyInstaller executable (onedir), use the directory containing the .exe
                target_dir = os.path.dirname(sys.executable)
            else:
                # If running from source, put DLLs next to python.exe (venv root) where PATH normally searches
                target_dir = os.path.dirname(sys.executable)
                
            progress_cb(0, "Locating required libraries...")
            cublas_url = get_wheel_url('nvidia-cublas-cu12')
            cudnn_url = get_wheel_url('nvidia-cudnn-cu12')
            
            _download_and_extract(cublas_url, target_dir, progress_cb, "Downloading NVIDIA cuBLAS")
            _download_and_extract(cudnn_url, target_dir, progress_cb, "Downloading NVIDIA cuDNN")
            
            log.info("GPU Fix complete. All DLLs extracted successfully.")
            done_cb(None)
        except Exception as e:
            log.error(f"GPU Fix failed: {e}")
            done_cb(str(e))
            
    threading.Thread(target=_run, daemon=True).start()
