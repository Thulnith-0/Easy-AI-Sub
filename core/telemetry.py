import json
import os
import time
from datetime import datetime
from .logger import log

class TelemetryTracker:
    def __init__(self):
        self.metrics = {
            "model_load_time": 0.0,
            "transcription_duration": 0.0,
            "real_time_speed_factor": 0.0,
            "export_duration": 0.0,
            "queue_throughput": 0,
            "failures": 0,
            "retry_counts": 0,
            "cpu_gpu_mode": "Unknown"
        }
    
    def log_metric(self, key, value):
        if key in self.metrics:
            self.metrics[key] = value
        log.info(f"[TELEMETRY] {key}: {value}")
        
    def increment(self, key):
        if key in self.metrics:
            self.metrics[key] += 1
            log.info(f"[TELEMETRY] {key} incremented to {self.metrics[key]}")

telemetry = TelemetryTracker()
