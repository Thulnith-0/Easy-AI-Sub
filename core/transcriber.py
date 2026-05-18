import os
import time
import threading
import gc
import sys
import re
from faster_whisper import WhisperModel
from .logger import log
from .subtitle_cleaner import clean_subtitles

class TqdmRedirector:
    def __init__(self, callback, model_size):
        self.callback = callback
        self.model_size = model_size
        self.original_stderr = sys.stderr

    def write(self, buf):
        pct_match = re.search(r'(\d+)%', buf)
        if pct_match:
            pct = pct_match.group(1)
            msg = f"Downloading {self.model_size}... {pct}%"
            # Extract ETA part like [00:05<00:30, 23.4MB/s]
            eta_match = re.search(r'\[(.*?)\]', buf)
            if eta_match:
                msg += f" [{eta_match.group(1)}]"
            self.callback(msg)
        self.original_stderr.write(buf)
        
    def flush(self):
        self.original_stderr.flush()

class TranscriberEngine:
    def __init__(self):
        self.model = None
        self.current_model_size = None
        self.current_compute_type = None
        self.current_device = "CPU"   # "CPU" or "CUDA"
        self.is_cancelled = False
        self.is_running = False
        self.cuda_error: str = ""     # set when CUDA DLL fallback occurred
        
    def unload_model(self):
        if self.model:
            log.info("Unloading Whisper model to free memory...")
            del self.model
            self.model = None
            self.current_model_size = None
            self.current_compute_type = None
            gc.collect()
            try:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except ImportError:
                pass
                
    def load_model(self, model_size="large-v3", performance_mode="Balanced",
                  progress_callback=None, device_override="auto"):
        compute_type = "float16"
        if performance_mode == "Faster":
            compute_type = "int8"
        elif performance_mode == "Maximum Accuracy":
            compute_type = "float32"
            
        if self.model and self.current_model_size == model_size and self.current_compute_type == compute_type:
            return
            
        self.unload_model()
            
        redirector = None
        if progress_callback:
            progress_callback(f"Loading {model_size} model...")
            redirector = TqdmRedirector(progress_callback, model_size)
            sys.stderr = redirector
            
        log.info(f"Loading Whisper model: {model_size} (Compute: {compute_type})")
        self.cuda_error = ""   # reset each load attempt

        # Pre-flight CUDA check — honour device_override from Settings
        device = "cpu"
        actual_compute_type = "int8"
        force = device_override.lower() if device_override else "auto"

        if force == "cpu":
            log.info("Device override: CPU forced.")
        else:
            try:
                import ctranslate2
                if ctranslate2.get_cuda_device_count() > 0:
                    device = "cuda"
                    actual_compute_type = compute_type
                    log.info(f"CUDA available: {ctranslate2.get_cuda_device_count()} device(s).")
                elif force == "cuda":
                    log.warning("CUDA forced but no device found — falling back to CPU.")
                else:
                    log.info("CUDA not available. Using CPU.")
            except Exception as cuda_check_err:
                # get_cuda_device_count() itself raised — DLL likely missing
                err_str = str(cuda_check_err)
                log.warning(f"CUDA pre-check failed: {err_str}")
                self.cuda_error = err_str
                device = "cpu"
                actual_compute_type = "int8"

        # Restore stderr BEFORE attempting model load so DLL error messages
        # don't get swallowed by the redirector.
        if redirector:
            sys.stderr = redirector.original_stderr
            redirector = None

        _DLL_KEYWORDS = ("cublas", "cudnn", "cufft", "nvrtc", "dll",
                         "no_such_file", "cannot be loaded", "load library")

        try:
            self.model = WhisperModel(model_size, device=device,
                                      compute_type=actual_compute_type)
            log.info(f"Model loaded on {device.upper()} successfully.")
        except Exception as e:
            err_str = str(e)
            is_dll = device == "cuda" and any(
                k in err_str.lower() for k in _DLL_KEYWORDS)
            log.warning(f"Model load on {device.upper()} failed: {err_str}")
            if is_dll:
                self.cuda_error = err_str
                log.info("DLL error detected. Retrying on CPU...")
            # Always fall back to CPU regardless of error type
            try:
                self.model = WhisperModel(model_size, device="cpu",
                                          compute_type="int8")
                device = "cpu"
                actual_compute_type = "int8"
                log.info("Model loaded on CPU (fallback) successfully.")
            except Exception as cpu_err:
                log.error(f"CPU fallback also failed: {cpu_err}")
                raise RuntimeError(
                    f"Model could not be loaded on GPU or CPU.\n"
                    f"GPU error: {err_str}\nCPU error: {cpu_err}"
                ) from cpu_err
        finally:
            if redirector:
                sys.stderr = redirector.original_stderr
            
        self.current_model_size  = model_size
        self.current_compute_type = actual_compute_type
        self.current_device       = "CUDA" if device == "cuda" else "CPU"
        
    def cancel(self):
        self.is_cancelled = True
        log.info("Transcription cancellation requested.")
        
    def transcribe(self, audio_path, language="auto", beam_size=5, vad_filter=True, 
                  progress_callback=None, start_time_callback=None, settings=None):
        self.is_cancelled = False
        self.is_running = True
        
        if settings is None:
            settings = {}
            
        try:
            lang_param = None if language == "auto" else language
            
            log.info(f"Starting transcription for {audio_path} (Lang: {language})")
            
            segments_generator, info = self.model.transcribe(
                audio_path,
                language=lang_param,
                task="transcribe",
                beam_size=beam_size,
                vad_filter=vad_filter,
                condition_on_previous_text=True
            )
            
            total_duration = info.duration
            log.info(f"Detected language: {info.language} with probability {info.language_probability}")
            
            if start_time_callback:
                start_time_callback()
                
            start_time = time.time()
            raw_segments = []
            
            for segment in segments_generator:
                if self.is_cancelled:
                    log.warning("Transcription loop broken due to cancellation.")
                    break
                    
                raw_segments.append({
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text,
                    "avg_logprob": getattr(segment, 'avg_logprob', 0),
                    "no_speech_prob": getattr(segment, 'no_speech_prob', 0)
                })
                
                if progress_callback and total_duration > 0:
                    percent = min(100, int((segment.end / total_duration) * 100))
                    elapsed = time.time() - start_time
                    speed = segment.end / elapsed if elapsed > 0 else 0
                    remaining = (total_duration - segment.end) / speed if speed > 0 else 0
                    
                    progress_callback(percent, remaining)
                    
            if self.is_cancelled:
                return None
                
            if progress_callback:
                progress_callback(100, 0, "Cleaning subtitles...")
                
            cleaned_segments = clean_subtitles(raw_segments, settings)
            return cleaned_segments
            
        except Exception as e:
            log.error(f"Transcription failed: {e}")
            raise
        finally:
            self.is_running = False

transcriber_engine = TranscriberEngine()
