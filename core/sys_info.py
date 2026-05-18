import psutil
try:
    import pynvml
    pynvml.nvmlInit()
    HAS_NVML = True
except Exception:
    HAS_NVML = False

def get_system_info():
    info = {
        "ram_percent": psutil.virtual_memory().percent,
        "ram_total": psutil.virtual_memory().total / (1024**3), # GB
        "vram_percent": 0,
        "vram_total": 0, # GB
        "has_gpu": False
    }
    
    if HAS_NVML:
        try:
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
            info["has_gpu"] = True
            info["vram_total"] = mem_info.total / (1024**3)
            info["vram_percent"] = (mem_info.used / mem_info.total) * 100
        except Exception:
            pass
            
    return info
