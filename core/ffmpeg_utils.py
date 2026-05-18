import subprocess
import os
import shutil
import psutil
from .logger import log

CREATE_NO_WINDOW = 0x08000000 if os.name == 'nt' else 0

class FFmpegManager:
    def __init__(self):
        self.active_processes = []
        
    def get_ffmpeg_path(self):
        local_ffmpeg = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "bin", "ffmpeg.exe"))
        if os.path.exists(local_ffmpeg):
            return local_ffmpeg
        
        system_ffmpeg = shutil.which("ffmpeg")
        if system_ffmpeg:
            return system_ffmpeg
            
        raise FileNotFoundError("FFmpeg executable not found. Please ensure it is in the 'bin' folder or system PATH.")

    def extract_audio(self, video_path, output_wav_path, timeout=600):
        ffmpeg_exe = self.get_ffmpeg_path()
        log.info(f"Using FFmpeg at: {ffmpeg_exe}")
        
        command = [
            ffmpeg_exe,
            "-y",
            "-i", video_path,
            "-nostdin",
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            output_wav_path
        ]
        
        kwargs = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True
        }
        if os.name == 'nt':
            kwargs["creationflags"] = CREATE_NO_WINDOW
            
        process = None
        try:
            process = subprocess.Popen(command, **kwargs)
            self.active_processes.append(process)
            
            stdout, stderr = process.communicate(timeout=timeout)
            
            if process.returncode != 0 and process.returncode is not None:
                err_msg = stderr[-500:] if stderr else "Unknown FFmpeg error"
                log.error(f"FFmpeg error:\n{err_msg}")
                raise RuntimeError(f"FFmpeg failed (Code {process.returncode}). File might be corrupted or unsupported.")
                
            log.info("Audio extraction completed successfully.")
            return True
            
        except subprocess.TimeoutExpired:
            log.error(f"FFmpeg extraction timed out after {timeout} seconds.")
            if process:
                self._kill_process_tree(process.pid)
            raise RuntimeError("Audio extraction timed out. The file may be extremely large or corrupted.")
        except Exception as e:
            if str(e) == "Cancelled":
                log.info("Extraction cancelled.")
            else:
                log.error(f"Failed to run FFmpeg: {e}")
            if process:
                self._kill_process_tree(process.pid)
            raise
        finally:
            if process in self.active_processes:
                self.active_processes.remove(process)
                
    def cancel_all(self):
        log.info(f"Cancelling {len(self.active_processes)} active FFmpeg processes...")
        for p in self.active_processes:
            try:
                self._kill_process_tree(p.pid)
            except:
                pass
        self.active_processes.clear()
        
    def _kill_process_tree(self, pid):
        try:
            parent = psutil.Process(pid)
            for child in parent.children(recursive=True):
                child.kill()
            parent.kill()
        except psutil.NoSuchProcess:
            pass

ffmpeg_manager = FFmpegManager()

def extract_audio(video_path, output_wav_path, timeout=600):
    return ffmpeg_manager.extract_audio(video_path, output_wav_path, timeout)
