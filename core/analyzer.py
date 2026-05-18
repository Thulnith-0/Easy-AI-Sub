from .logger import log

def analyze_subtitles(segments):
    if not segments:
        return {
            "grade": "Failed",
            "avg_cps": 0,
            "max_cps": 0,
            "short_count": 0,
            "overlap_count": 0,
            "hallucination_risk": "High"
        }
        
    total_cps = 0
    max_cps = 0
    short_count = 0
    overlap_count = 0
    high_no_speech = 0
    low_logprob = 0
    
    prev_end = -1
    
    for seg in segments:
        duration = seg['end'] - seg['start']
        # Strip newlines for more accurate char count for reading speed
        text_len = len(seg['text'].replace('\n', ' '))
        
        cps = text_len / duration if duration > 0 else 0
        total_cps += cps
        if cps > max_cps: max_cps = cps
        
        if duration < 0.8:
            short_count += 1
            
        if seg['start'] < prev_end:
            overlap_count += 1
        prev_end = seg['end']
        
        no_speech = seg.get('no_speech_prob', 0)
        logprob = seg.get('avg_logprob', 0)
        
        if no_speech > 0.6: high_no_speech += 1
        if logprob < -1.0: low_logprob += 1
        
    avg_cps = total_cps / len(segments)
    
    grade = "Excellent"
    hallucination_risk = "Low"
    
    if high_no_speech > len(segments) * 0.1 or low_logprob > len(segments) * 0.2:
        hallucination_risk = "High"
        grade = "Needs Review"
    elif high_no_speech > 0 or low_logprob > 0:
        hallucination_risk = "Medium"
        if grade == "Excellent": grade = "Good"
        
    if avg_cps > 22 or max_cps > 30:
        grade = "Needs Review"
    elif avg_cps > 18:
        if grade == "Excellent": grade = "Good"
        
    if short_count > len(segments) * 0.15:
        if grade == "Excellent": grade = "Good"
        
    if overlap_count > 0:
        grade = "Needs Review"
        
    log.info(f"Analyzer Grade: {grade} (CPS avg: {avg_cps:.1f}, max: {max_cps:.1f}, risk: {hallucination_risk})")
        
    return {
        "grade": grade,
        "avg_cps": round(avg_cps, 1),
        "max_cps": round(max_cps, 1),
        "short_count": short_count,
        "overlap_count": overlap_count,
        "hallucination_risk": hallucination_risk
    }
