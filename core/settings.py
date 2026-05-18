import json
import os
from .logger import log

SETTINGS_FILE = "settings.json"

DEFAULT_SETTINGS = {
    "preset": "Cinematic",
    "max_chars_per_line": 45,
    "max_lines": 2,
    "min_duration": 1.0,
    "merge_gap": 0.6,
    "hallucination_filter_strength": "Medium",
    "ai_correction": True,
    "export_encoding": "utf-8",
    "keep_temp_files": False,
    "auto_open_output": True,
    "debug_logging": False
}

PRESETS = {
    "Cinematic": {"max_chars_per_line": 45, "max_lines": 2, "min_duration": 1.0, "merge_gap": 0.6, "hallucination_filter_strength": "Medium"},
    "TikTok/Reels": {"max_chars_per_line": 25, "max_lines": 1, "min_duration": 0.5, "merge_gap": 0.8, "hallucination_filter_strength": "High"},
    "YouTube": {"max_chars_per_line": 50, "max_lines": 2, "min_duration": 1.0, "merge_gap": 0.3, "hallucination_filter_strength": "Medium"},
    "Anime Style": {"max_chars_per_line": 60, "max_lines": 2, "min_duration": 1.5, "merge_gap": 0.2, "hallucination_filter_strength": "Low"},
    "Fast Dialogue": {"max_chars_per_line": 40, "max_lines": 2, "min_duration": 0.4, "merge_gap": 0.2, "hallucination_filter_strength": "Low"},
    "Maximum Accuracy": {"max_chars_per_line": 50, "max_lines": 2, "min_duration": 0.5, "merge_gap": 0.0, "hallucination_filter_strength": "Low"}
}

def apply_preset(settings_dict, preset_name):
    if preset_name in PRESETS:
        settings_dict.update(PRESETS[preset_name])
        settings_dict["preset"] = preset_name

def load_settings():
    if not os.path.exists(SETTINGS_FILE):
        return DEFAULT_SETTINGS.copy()
    try:
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            merged = DEFAULT_SETTINGS.copy()
            merged.update(data)
            return merged
    except Exception as e:
        log.error(f"Failed to load settings: {e}")
        return DEFAULT_SETTINGS.copy()

def save_settings(settings_dict):
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings_dict, f, indent=4)
        log.info("Settings saved successfully.")
    except Exception as e:
        log.error(f"Failed to save settings: {e}")

current_settings = load_settings()
