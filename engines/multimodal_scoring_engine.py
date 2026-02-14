def calculate_interview_overall_score(audio_overall_score, video_score=None):
    if video_score is None:
        return round(float(audio_overall_score), 2)
    return round((float(audio_overall_score) * 0.7) + (float(video_score) * 0.3), 2)
