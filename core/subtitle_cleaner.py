from .logger import log
import re

def split_long_text(text, max_length):
    if len(text) <= max_length:
        return text
    
    words = text.split(' ')
    if len(words) <= 1:
        return text
        
    mid = len(words) // 2
    return ' '.join(words[:mid]) + '\n' + ' '.join(words[mid:])

def is_hallucination(text, avg_logprob, no_speech_prob, strength="Medium"):
    if not text.strip():
        return True
        
    if strength == "Low":
        if no_speech_prob > 0.95 or (avg_logprob < -1.5 and no_speech_prob > 0.8):
            return True
    elif strength == "High":
        if no_speech_prob > 0.6 or avg_logprob < -1.0:
            return True
    else:
        if no_speech_prob > 0.8 or (avg_logprob < -1.2 and no_speech_prob > 0.6):
            return True
            
    cleaned = re.sub(r'\[.*?\]|\(.*?\)', '', text).strip()
    if not cleaned and len(text) > 0:
        if strength == "High": return True
        
    return False

def apply_ai_correction(text):
    # 1. Multiple spaces
    text = re.sub(r'\s+', ' ', text).strip()
    
    # 2. Clean isolated punctuation
    if re.match(r'^[^\w\s]+$', text):
        return ""
        
    # 3. Light English capitalization
    if text and text[0].isascii() and text[0].isalpha():
        text = text[0].upper() + text[1:]
        
    return text

def clean_subtitles(raw_segments, settings):
    merge_gap_threshold = settings.get("merge_gap", 0.5)
    min_duration = settings.get("min_duration", 0.8)
    max_line_length = settings.get("max_chars_per_line", 45)
    halluc_strength = settings.get("hallucination_filter_strength", "Medium")
    do_correction = settings.get("ai_correction", True)
    
    cleaned = []
    
    for segment in raw_segments:
        text = segment['text'].strip()
        
        if is_hallucination(text, segment.get('avg_logprob', 0), segment.get('no_speech_prob', 0), halluc_strength):
            continue
            
        if do_correction:
            text = apply_ai_correction(text)
            if not text: continue
            
        start = segment['start']
        end = segment['end']
        duration = end - start
        
        merged = False
        if cleaned:
            prev_seg = cleaned[-1]
            gap = start - prev_seg['end']
            
            if gap <= merge_gap_threshold and gap >= 0:
                combined_text = prev_seg['text'] + " " + text
                prev_duration = prev_seg['end'] - prev_seg['start']
                if duration <= min_duration or prev_duration <= min_duration or len(combined_text) <= max_line_length:
                    prev_seg['end'] = end
                    prev_seg['text'] = combined_text
                    merged = True
                    
                    if len(prev_seg['text']) > max_line_length and '\n' not in prev_seg['text']:
                        prev_seg['text'] = split_long_text(prev_seg['text'], max_line_length)
        
        if not merged:
            if len(text) > max_line_length and '\n' not in text:
                text = split_long_text(text, max_line_length)
                
            cleaned.append({
                'start': start,
                'end': end,
                'text': text
            })
            
    final_pass = []
    for i, seg in enumerate(cleaned):
        if i > 0:
            if seg['start'] < final_pass[-1]['end']:
                seg['start'] = final_pass[-1]['end']
            
            if seg['start'] >= seg['end']:
                continue
                
        final_pass.append(seg)
                
    log.info(f"Cleaned subtitles: {len(raw_segments)} raw -> {len(final_pass)} clean")
    return final_pass
