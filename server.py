import os
import threading
import time
from flask import Flask, request, jsonify
from flask_cors import CORS

from core.sys_info import get_system_info
from core.transcriber import transcriber_engine
from core.ffmpeg_utils import extract_audio, ffmpeg_manager
from core.srt_writer import write_srt
from core.json_writer import write_json
from core.txt_writer import write_txt
from core.logger import log
from core.settings import current_settings
from core.analyzer import analyze_subtitles
from core.telemetry import telemetry

app = Flask(__name__)
CORS(app)

class Engine:
    def __init__(self):
        self.queue_items = []
        self.output_folder = ""
        self.is_processing = False
        self.model_var = "large-v3"
        self.perf_var = "Balanced"
        self.device_var = "Auto Detect"
        self.last_sys_info = {}
        
        # Background sys info tick
        threading.Thread(target=self._sys_info_loop, daemon=True).start()

    def _sys_info_loop(self):
        while True:
            try:
                self.last_sys_info = get_system_info()
            except Exception:
                pass
            time.sleep(5)

    def add_videos(self, files):
        added = 0
        for f in files:
            f = os.path.normpath(f)
            if not any(i["path"] == f for i in self.queue_items):
                self.queue_items.append({
                    "path": f, "status": "queued",
                    "segments": None, "error": "", "full_error": "",
                    "progress": "Ready",
                    "percent": 0,
                    "stage": "queued",
                    "elapsed": 0.0,
                    "remaining": 0.0,
                })
                if not self.output_folder:
                    self.output_folder = os.path.dirname(f)
                added += 1
        return added

    def start_processing(self):
        if self.is_processing:
            return False
        queued = [i for i in self.queue_items if i["status"] == "queued"]
        if not queued:
            return False
        
        self.is_processing = True
        threading.Thread(target=self._processing_loop, daemon=True).start()
        return True

    def cancel_processing(self):
        ffmpeg_manager.cancel_all()
        transcriber_engine.cancel()

    def _processing_loop(self):
        try:
            first = next((i for i in self.queue_items if i["status"] == "queued"), None)
            if first:
                first["status"] = "processing"
                first["progress"] = "Loading AI Model…"

            def _mprog(msg):
                if first:
                    first["progress"] = msg

            t0 = time.time()
            device_map = {
                "CUDA GPU": "cuda",
                "CPU": "cpu",
                "Auto Detect": "auto"
            }
            transcriber_engine.load_model(
                self.model_var, self.perf_var,
                progress_callback=_mprog,
                device_override=device_map.get(self.device_var, "auto")
            )
            telemetry.log_metric("model_load_time", round(time.time() - t0, 2))

            for item in self.queue_items:
                if transcriber_engine.is_cancelled:
                    break
                if item["status"] == "queued":
                    item["status"] = "processing"
                elif item["status"] == "processing" and item.get("progress") == "Loading AI Model…":
                    pass
                else:
                    continue
                self._process_item(item)

        except Exception:
            log.exception("Processing loop error")
        finally:
            self.is_processing = False
            if transcriber_engine.is_cancelled:
                transcriber_engine.is_cancelled = False

    def _process_item(self, item):
        video_path = item["path"]
        base_name = os.path.splitext(os.path.basename(video_path))[0]
        wav_path = os.path.join(self.output_folder, f"{base_name}_temp.wav")
        try:
            item["progress"] = "Extracting Audio…"
            item["percent"] = 5
            t0 = time.time()
            
            extracted = extract_audio(video_path, wav_path)
            if not extracted:
                raise RuntimeError("Audio extraction failed")
                
            item["progress"] = "Transcribing…"
            item["percent"] = 15
            
            def _prog(p):
                item["percent"] = int(15 + p.get("progress", 0) * 0.8)
                item["remaining"] = p.get("remaining", 0)
            
            res = transcriber_engine.transcribe(wav_path, progress_callback=_prog)
            
            item["progress"] = "Saving files…"
            item["percent"] = 98
            
            segs = res.get("segments", [])
            item["segments"] = segs
            
            write_srt(segs, os.path.join(self.output_folder, f"{base_name}.srt"))
            write_json(segs, os.path.join(self.output_folder, f"{base_name}.json"))
            write_txt(segs, os.path.join(self.output_folder, f"{base_name}.txt"))
            
            item["analysis"] = analyze_subtitles(segs)
            item["status"] = "completed"
            item["progress"] = "Done"
            item["percent"] = 100
            
            telemetry.log_metric("transcription_time", round(time.time() - t0, 2))
            
        except Exception as e:
            item["status"] = "failed"
            item["error"] = str(e)
            item["progress"] = "Failed"
            log.exception(f"Failed to process {video_path}")
        finally:
            if os.path.exists(wav_path):
                try:
                    os.remove(wav_path)
                except Exception:
                    pass

engine = Engine()

@app.route("/api/state", methods=["GET"])
def get_state():
    return jsonify({
        "queue_items": engine.queue_items,
        "output_folder": engine.output_folder,
        "is_processing": engine.is_processing,
        "model_var": engine.model_var,
        "perf_var": engine.perf_var,
        "device_var": engine.device_var,
        "sys_info": engine.last_sys_info
    })

@app.route("/api/add_videos", methods=["POST"])
def add_videos():
    data = request.json
    files = data.get("files", [])
    log.info(f"Received add_videos request with files: {files}")
    
    added = engine.add_videos(files)
    log.info(f"Successfully added {added} videos out of {len(files)}")
    return jsonify({"success": True, "added": added})

@app.route("/api/start", methods=["POST"])
def start_processing():
    success = engine.start_processing()
    return jsonify({"success": success})

@app.route("/api/cancel", methods=["POST"])
def cancel_processing():
    engine.cancel_processing()
    return jsonify({"success": True})

@app.route("/api/remove", methods=["POST"])
def remove_item():
    path = request.json.get("path")
    engine.queue_items = [i for i in engine.queue_items if i["path"] != path]
    return jsonify({"success": True})

@app.route("/api/set_model", methods=["POST"])
def set_model():
    engine.model_var = request.json.get("model", "large-v3")
    return jsonify({"success": True})

@app.route("/api/set_perf", methods=["POST"])
def set_perf():
    engine.perf_var = request.json.get("perf", "Balanced")
    return jsonify({"success": True})

@app.route("/api/set_device", methods=["POST"])
def set_device():
    engine.device_var = request.json.get("device", "Auto Detect")
    return jsonify({"success": True})

@app.route("/api/set_output", methods=["POST"])
def set_output():
    engine.output_folder = request.json.get("folder", "")
    return jsonify({"success": True})

@app.route("/api/models_status", methods=["GET"])
def get_models_status():
    status = {}
    try:
        from huggingface_hub.constants import HF_HUB_CACHE
        cache_dir = HF_HUB_CACHE
    except ImportError:
        cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
        
    models_to_check = ["tiny", "base", "small", "medium", "large-v1", "large-v2", "large-v3"]
    for m in models_to_check:
        repo_id = f"models--Systran--faster-whisper-{m}"
        model_path = os.path.join(cache_dir, repo_id)
        if os.path.exists(model_path):
            # Calculate size
            total_size = 0
            for dirpath, _, filenames in os.walk(model_path):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    if not os.path.islink(fp):
                        total_size += os.path.getsize(fp)
            status[m] = {"downloaded": True, "size": total_size}
        else:
            status[m] = {"downloaded": False, "size": 0}
            
    return jsonify({"status": status})

@app.route("/api/delete_model", methods=["POST"])
def delete_model():
    model_id = request.json.get("model")
    try:
        from huggingface_hub.constants import HF_HUB_CACHE
        cache_dir = HF_HUB_CACHE
    except ImportError:
        cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
        
    repo_id = f"models--Systran--faster-whisper-{model_id}"
    model_path = os.path.join(cache_dir, repo_id)
    
    if os.path.exists(model_path):
        import shutil
        try:
            shutil.rmtree(model_path)
            return jsonify({"success": True})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})
            
    return jsonify({"success": False, "error": "Not found"})

download_progress = {}
download_cancelled = {}

@app.route("/api/download_model", methods=["POST"])
def api_download_model():
    model_size = request.json.get("model")
    if not model_size:
        return jsonify({"success": False})
        
    download_cancelled[model_size] = False
        
    def download_task():
        try:
            from faster_whisper import download_model
            from core.transcriber import TqdmRedirector
            import sys
            
            def cb(msg):
                if download_cancelled.get(model_size):
                    raise SystemExit("Download cancelled by user")
                download_progress[model_size] = msg
                
            redirector = TqdmRedirector(cb, model_size)
            original_stderr = sys.stderr
            sys.stderr = redirector
            try:
                download_progress[model_size] = f"Starting download for {model_size}..."
                download_model(model_size)
                download_progress[model_size] = "Done"
            finally:
                sys.stderr = original_stderr
        except BaseException as e:
            if isinstance(e, SystemExit) and "cancelled" in str(e):
                download_progress[model_size] = "Cancelled"
            else:
                download_progress[model_size] = f"Error: {e}"
            
    import threading
    threading.Thread(target=download_task, daemon=True).start()
    return jsonify({"success": True})

@app.route("/api/cancel_download", methods=["POST"])
def api_cancel_download():
    model_size = request.json.get("model")
    if model_size:
        download_cancelled[model_size] = True
    return jsonify({"success": True})

@app.route("/api/download_status", methods=["GET"])
def get_download_status():
    return jsonify({"progress": download_progress})

@app.route("/api/recommend_settings", methods=["POST"])
def recommend_settings():
    has_cuda = False
    vram_gb = 0
    try:
        import torch
        if torch.cuda.is_available():
            has_cuda = True
            vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
    except Exception:
        pass
        
    recommended_model = "small"
    recommended_perf = "Balanced"
    
    if has_cuda:
        if vram_gb >= 9.5:
            recommended_model = "large-v3"
            recommended_perf = "Speed"
        elif vram_gb >= 4.5:
            recommended_model = "medium"
            recommended_perf = "Balanced"
        elif vram_gb >= 1.8:
            recommended_model = "small"
            recommended_perf = "Memory Saving"
        else:
            recommended_model = "base"
            recommended_perf = "Memory Saving"
    else:
        # CPU fallback
        recommended_model = "tiny"
        recommended_perf = "Balanced"
        
    engine.model_var = recommended_model
    engine.perf_var = recommended_perf
    
    return jsonify({"success": True, "model": recommended_model, "perf": recommended_perf})

if __name__ == "__main__":
    app.run(port=8080, debug=False, use_reloader=False)
