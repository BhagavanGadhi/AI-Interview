import os
from statistics import mean

from core.schema import VideoResult


def _clamp_0_10(value):
    return round(max(0.0, min(10.0, float(value))), 2)


def _fallback_result(reason):
    return VideoResult(
        score=5.0,
        eye_contact_score=5.0,
        posture_score=5.0,
        facial_expression_score=5.0,
        gesture_score=5.0,
        head_stability_score=5.0,
        frame_coverage=0.0,
        meta={"provider": "fallback", "reason": reason},
    )


def analyze_video_interview(video_path):
    if not video_path:
        return _fallback_result("no_video_provided")
    if not os.path.exists(video_path):
        return _fallback_result("video_file_not_found")

    try:
        import cv2
        import mediapipe as mp
    except Exception as exc:
        return _fallback_result(f"missing_video_dependencies: {exc}")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return _fallback_result("cannot_open_video")

    mp_face = mp.solutions.face_mesh.FaceMesh(
        static_image_mode=False, max_num_faces=1, refine_landmarks=True
    )
    mp_pose = mp.solutions.pose.Pose(static_image_mode=False)

    total_frames = 0
    analyzed_frames = 0

    eye_scores = []
    posture_scores = []
    expr_scores = []
    gesture_scores = []
    head_stability = []

    prev_nose = None
    prev_left_wrist = None
    prev_right_wrist = None

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            total_frames += 1
            if total_frames % 3 != 0:
                continue

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face = mp_face.process(rgb)
            pose = mp_pose.process(rgb)
            analyzed_frames += 1

            frame_eye = 5.0
            frame_expr = 5.0
            frame_head = 5.0
            frame_posture = 5.0
            frame_gesture = 5.0

            # Face metrics: eye contact + expression + head stability
            if face.multi_face_landmarks:
                lm = face.multi_face_landmarks[0].landmark
                left_eye = lm[33]
                right_eye = lm[263]
                nose = lm[1]
                mouth_l = lm[61]
                mouth_r = lm[291]
                mouth_u = lm[13]
                mouth_d = lm[14]

                eye_balance = 1.0 - abs((nose.x - left_eye.x) - (right_eye.x - nose.x))
                frame_eye = _clamp_0_10(eye_balance * 10)

                mouth_width = abs(mouth_r.x - mouth_l.x)
                mouth_open = abs(mouth_d.y - mouth_u.y)
                frame_expr = _clamp_0_10((mouth_width * 25) + (mouth_open * 40))

                if prev_nose is not None:
                    dx = abs(nose.x - prev_nose[0])
                    dy = abs(nose.y - prev_nose[1])
                    movement = dx + dy
                    frame_head = _clamp_0_10(10 - movement * 80)
                prev_nose = (nose.x, nose.y)

            # Pose metrics: posture + gestures
            if pose.pose_landmarks:
                pl = pose.pose_landmarks.landmark
                l_sh = pl[11]
                r_sh = pl[12]
                l_wr = pl[15]
                r_wr = pl[16]

                shoulder_tilt = abs(l_sh.y - r_sh.y)
                frame_posture = _clamp_0_10(10 - shoulder_tilt * 40)

                gesture_movement = 0.0
                if prev_left_wrist is not None:
                    gesture_movement += abs(l_wr.x - prev_left_wrist[0]) + abs(l_wr.y - prev_left_wrist[1])
                if prev_right_wrist is not None:
                    gesture_movement += abs(r_wr.x - prev_right_wrist[0]) + abs(r_wr.y - prev_right_wrist[1])
                prev_left_wrist = (l_wr.x, l_wr.y)
                prev_right_wrist = (r_wr.x, r_wr.y)
                frame_gesture = _clamp_0_10(min(10, gesture_movement * 120))

            eye_scores.append(frame_eye)
            posture_scores.append(frame_posture)
            expr_scores.append(frame_expr)
            gesture_scores.append(frame_gesture)
            head_stability.append(frame_head)
    finally:
        cap.release()
        mp_face.close()
        mp_pose.close()

    if analyzed_frames == 0:
        return _fallback_result("no_frames_analyzed")

    eye_score = _clamp_0_10(mean(eye_scores))
    posture_score = _clamp_0_10(mean(posture_scores))
    expr_score = _clamp_0_10(mean(expr_scores))
    gesture_score = _clamp_0_10(mean(gesture_scores))
    head_score = _clamp_0_10(mean(head_stability))
    coverage = round(analyzed_frames / total_frames, 3) if total_frames else 0.0

    overall = _clamp_0_10(
        (eye_score * 0.25)
        + (posture_score * 0.2)
        + (expr_score * 0.2)
        + (gesture_score * 0.15)
        + (head_score * 0.2)
    )

    return VideoResult(
        score=overall,
        eye_contact_score=eye_score,
        posture_score=posture_score,
        facial_expression_score=expr_score,
        gesture_score=gesture_score,
        head_stability_score=head_score,
        frame_coverage=coverage,
        meta={
            "provider": "opencv+mediapipe",
            "total_frames": total_frames,
            "analyzed_frames": analyzed_frames,
        },
    )
