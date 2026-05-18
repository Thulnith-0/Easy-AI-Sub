from .logger import log

def format_timestamp(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    msecs = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{msecs:03d}"

def write_srt(segments, output_path):
    # Pre-export validation
    if output_path.lower().endswith(('.mp4', '.mkv', '.avi', '.mov', '.wav')):
        raise ValueError("Safety mechanism triggered: Cannot overwrite a media file with an SRT.")
        
    valid_segments = []
    prev_end = -1
    
    for seg in segments:
        text = seg['text'].strip()
        if not text:
            continue # Skip empty
            
        start = seg['start']
        end = seg['end']
        
        # Negative timestamp check
        if start < 0: start = 0
        if end < 0: end = 0
        if start >= end:
            continue
            
        # Overlap correction
        if start < prev_end:
            start = prev_end
            if start >= end:
                continue
                
        prev_end = end
        
        valid_segments.append({
            'start': start,
            'end': end,
            'text': text
        })
        
    log.info(f"Writing {len(valid_segments)} valid segments to SRT.")
    with open(output_path, 'w', encoding='utf-8') as f:
        for idx, seg in enumerate(valid_segments, 1):
            start = format_timestamp(seg['start'])
            end = format_timestamp(seg['end'])
            f.write(f"{idx}\n")
            f.write(f"{start} --> {end}\n")
            f.write(f"{seg['text']}\n\n")
