import os
import urllib.request
import zipfile
import shutil
import ssl

BIN_DIR = "bin"
FFMPEG_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
ZIP_PATH = os.path.join(BIN_DIR, "ffmpeg.zip")
EXE_PATH = os.path.join(BIN_DIR, "ffmpeg.exe")

def download_ffmpeg():
    if not os.path.exists(BIN_DIR):
        os.makedirs(BIN_DIR)
    
    if os.path.exists(EXE_PATH):
        print("FFmpeg is already installed in the bin folder.")
        return

    print("Downloading FFmpeg (this might take a minute)...")
    
    # Bypass SSL verification if any issues occur on user's machine
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    with urllib.request.urlopen(FFMPEG_URL, context=ctx) as response, open(ZIP_PATH, 'wb') as out_file:
        shutil.copyfileobj(response, out_file)
    
    print("Extracting FFmpeg...")
    with zipfile.ZipFile(ZIP_PATH, 'r') as zip_ref:
        for file in zip_ref.namelist():
            if file.endswith("ffmpeg.exe"):
                zip_ref.extract(file, BIN_DIR)
                extracted_path = os.path.join(BIN_DIR, file)
                shutil.move(extracted_path, EXE_PATH)
                break
    
    print("Cleaning up temporary files...")
    os.remove(ZIP_PATH)
    
    # Remove the extracted empty directory structure
    for item in os.listdir(BIN_DIR):
        item_path = os.path.join(BIN_DIR, item)
        if os.path.isdir(item_path):
            shutil.rmtree(item_path)
            
    print("FFmpeg setup complete.")

if __name__ == "__main__":
    download_ffmpeg()
