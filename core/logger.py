import logging
from logging.handlers import RotatingFileHandler
import sys
import os
import zipfile
from datetime import datetime

LOG_FILE = 'app_log.txt'

def setup_logger():
    logger = logging.getLogger("EasyAISub")
    logger.setLevel(logging.DEBUG)
    
    if not logger.handlers:
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        
        try:
            # 5 MB max per file, keep 3 backups
            fh = RotatingFileHandler(LOG_FILE, maxBytes=5*1024*1024, backupCount=3, encoding='utf-8')
            fh.setLevel(logging.DEBUG)
            fh.setFormatter(formatter)
            logger.addHandler(fh)
        except Exception as e:
            print(f"Failed to create file logger: {e}")
            
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.INFO)
        ch.setFormatter(formatter)
        logger.addHandler(ch)
        
    return logger

log = setup_logger()

def export_diagnostics(output_folder):
    """Exports logs, settings, and basic sys info to a zip file in output_folder."""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_path = os.path.join(output_folder, f"easy_ai_sub_diagnostics_{timestamp}.zip")
        
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            # Add logs
            if os.path.exists(LOG_FILE):
                zipf.write(LOG_FILE, arcname="app_log.txt")
            for i in range(1, 4):
                bak_file = f"{LOG_FILE}.{i}"
                if os.path.exists(bak_file):
                    zipf.write(bak_file, arcname=f"app_log.txt.{i}")
                    
            # Add settings
            if os.path.exists("settings.json"):
                zipf.write("settings.json", arcname="settings.json")
                
        log.info(f"Diagnostics exported to {zip_path}")
        return True, zip_path
    except Exception as e:
        log.error(f"Failed to export diagnostics: {e}")
        return False, str(e)
