"""
+=====================================================================+
|   GESTURE TEST SUITE                                                |
|   Verifies all gestures before you use them in-game.                |
|   Hold each gesture for 2 seconds to PASS.                          |
+=====================================================================+
"""

import cv2
import mediapipe as mp
import math
import time
import platform
import sys

IS_WIN = platform.system() == 'Windows'

# Ã¢â€â‚¬Ã¢â€â‚¬ MediaPipe setup Ã¢â€â‚¬Ã¢â€â‚¬
hands_det = mp.solutions.hands.Hands(
    static_image_mode=False, max_num_hands=2,
    model_complexity=0, min_detection_confidence=0.6, min_tracking_confidence=0.5)
face_det = mp.solutions.face_mesh.FaceMesh(
    static_image_mode=False, max_num_faces=1,
    refine_landmarks=False, min_detection_confidence=0.6, min_tracking_confidence=0.5)

# Ã¢â€â‚¬Ã¢â€â‚¬ Detection helpers (same as main.py) Ã¢â€â‚¬Ã¢â€â‚¬
def steering_angle(lw, rw):
    return math.degrees(math.atan2(rw.y - lw.y, rw.x - lw.x))

def finger_up(lm, tip, pip):
    return lm[tip].y < lm[pip].y

def is_open_palm(lm):
    return (finger_up(lm, 8, 6) and finger_up(lm, 12, 10) and
            finger_up(lm, 16, 14) and finger_up(lm, 20, 18) and
            lm[4].y < lm[3].y)

def is_fist(lm):
    """All four fingers curled = fist."""
    return (not finger_up(lm, 8, 6) and not finger_up(lm, 12, 10) and
            not finger_up(lm, 16, 14) and not finger_up(lm, 20, 18))

def pointing_direction(lm):
    if not finger_up(lm, 8, 6):   return None
    if finger_up(lm, 12, 10):     return None
    if finger_up(lm, 16, 14):     return None
    if finger_up(lm, 20, 18):     return None
    dx = lm[8].x - lm[5].x
    if   dx >  0.06: return 'right'
    elif dx < -0.06: return 'left'
    return None

def head_roll(fl):
    return fl[263].y - fl[33].y

def head_pitch_ratio(fl):
    n, c, f = fl[1], fl[152], fl[10]
    nc = math.hypot(n.x - c.x, n.y - c.y)
    nf = math.hypot(n.x - f.x, n.y - f.y)
    return nc / nf if nf > 1e-4 else 1.0

# Ã¢â€â‚¬Ã¢â€â‚¬ Hand drawing Ã¢â€â‚¬Ã¢â€â‚¬
_HC = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
       (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),
       (13,17),(17,18),(18,19),(19,20),(0,17)]

def draw_hand(frame, hlm, w, h, col=(0,255,100)):
    pts = [(int(l.x * w), int(l.y * h)) for l in hlm.landmark]
    for a, b in _HC:
        cv2.line(frame, pts[a], pts[b], col, 1, cv2.LINE_AA)


# Ã¢â€â‚¬Ã¢â€â‚¬ Colours Ã¢â€â‚¬Ã¢â€â‚¬
GREEN  = (0, 255, 100)
RED    = (0, 80, 255)
CYAN   = (255, 220, 0)
YELLOW = (0, 230, 255)
WHITE  = (255, 255, 255)
GRAY   = (140, 140, 140)
DARK   = (30, 30, 30)
ORANGE = (0, 165, 255)
MAGENTA= (255, 0, 180)


# Ã¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€Â
#  TEST DEFINITIONS
# Ã¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€Â

HOLD_SEC = 2.0  # seconds to hold gesture to pass

TESTS = [
    {
        'name': 'STEER LEFT',
        'icon': '<--',
        'instruction': 'Raise BOTH hands like a steering wheel.\nTilt RIGHT hand UP, LEFT hand DOWN.',
        'key_output': 'Left Arrow',
    },
    {
        'name': 'STEER RIGHT',
        'icon': '-->',
        'instruction': 'Raise BOTH hands like a steering wheel.\nTilt LEFT hand UP, RIGHT hand DOWN.',
        'key_output': 'Right Arrow',
    },
    {
        'name': 'HEAD DRIFT LEFT',
        'icon': '<~>',
        'instruction': 'Tilt your HEAD to the LEFT.\n(Left ear toward left shoulder)',
        'key_output': 'Down Arrow + Left Arrow',
    },
    {
        'name': 'HEAD DRIFT RIGHT',
        'icon': '<~>',
        'instruction': 'Tilt your HEAD to the RIGHT.\n(Right ear toward right shoulder)',
        'key_output': 'Down Arrow + Right Arrow',
    },
    {
        'name': 'NITRO (HEAD DOWN)',
        'icon': 'vvv',
        'instruction': 'Look DOWN (chin toward chest).\nHold for 2 seconds.',
        'key_output': 'Space',
    },
    {
        'name': 'OPEN PALM (MOUSE)',
        'icon': '(o)',
        'instruction': 'Raise ONE hand with ALL fingers open.\nYour cursor should move with your hand.',
        'key_output': 'Mouse Move',
    },
    {
        'name': 'FIST CLICK (MOUSE)',
        'icon': '[x]',
        'instruction': 'Raise ONE hand with OPEN PALM first,\nthen CLOSE into a FIST to click.',
        'key_output': 'Mouse Left Click',
    },
    {
        'name': 'POINT RIGHT (MEDIA NEXT)',
        'icon': '>>|',
        'instruction': 'Raise ONE hand.\nExtend ONLY your index finger, point RIGHT.\n(Curl middle, ring, pinky)',
        'key_output': 'Media Next Track',
    },
]


# Ã¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€Â
#  DETECTION FOR EACH TEST
# Ã¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€Â

def detect_gesture(test_index, hr, fr, fw, fh):
    """Returns True if the gesture for test_index is currently detected."""
    n_hands = 0
    left_h = right_h = None
    single_lm = None

    if hr.multi_hand_landmarks:
        n_hands = len(hr.multi_hand_landmarks)
        if n_hands >= 2:
            h_a, h_b = hr.multi_hand_landmarks[0], hr.multi_hand_landmarks[1]
            if h_a.landmark[0].x < h_b.landmark[0].x:
                left_h, right_h = h_a, h_b
            else:
                left_h, right_h = h_b, h_a
        elif n_hands == 1:
            single_lm = hr.multi_hand_landmarks[0]

    fl = None
    if fr.multi_face_landmarks:
        fl = fr.multi_face_landmarks[0].landmark

    # Test 0: STEER LEFT
    if test_index == 0:
        if n_hands == 2 and left_h and right_h:
            a = steering_angle(left_h.landmark[0], right_h.landmark[0])
            return a < -5
        return False

    # Test 1: STEER RIGHT
    if test_index == 1:
        if n_hands == 2 and left_h and right_h:
            a = steering_angle(left_h.landmark[0], right_h.landmark[0])
            return a > 5
        return False

    # Test 2: HEAD DRIFT LEFT
    if test_index == 2:
        if fl:
            return head_roll(fl) < -0.025
        return False

    # Test 3: HEAD DRIFT RIGHT
    if test_index == 3:
        if fl:
            return head_roll(fl) > 0.025
        return False

    # Test 4: NITRO (HEAD DOWN)
    if test_index == 4:
        if fl:
            return head_pitch_ratio(fl) < 0.75
        return False

    # Test 5: OPEN PALM
    if test_index == 5:
        if n_hands == 1 and single_lm:
            return is_open_palm(single_lm.landmark)
        return False

    # Test 6: FIST CLICK (detect fist after palm was shown)
    if test_index == 6:
        if n_hands == 1 and single_lm:
            return is_fist(single_lm.landmark)
        return False

    # Test 7: POINT RIGHT
    if test_index == 7:
        if n_hands == 1 and single_lm:
            return pointing_direction(single_lm.landmark) == 'right'
        return False

    return False


# Ã¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€Â
#  DRAW OVERLAY
# Ã¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€Â

def draw_test_overlay(frame, test_idx, total, test_info, detected, hold_progress, status):
    h, w = frame.shape[:2]

    # Dark overlay for readability
    ov = frame.copy()
    cv2.rectangle(ov, (0, 0), (w, 90), DARK, -1)
    cv2.rectangle(ov, (0, h - 70), (w, h), DARK, -1)
    cv2.addWeighted(ov, 0.75, frame, 0.25, 0, frame)

    # Header
    header = f"TEST {test_idx + 1}/{total}:  {test_info['name']}"
    cv2.putText(frame, header, (12, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.65, CYAN, 2, cv2.LINE_AA)

    # Instruction (multi-line)
    lines = test_info['instruction'].split('\n')
    for i, line in enumerate(lines):
        cv2.putText(frame, line, (12, 50 + i * 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, WHITE, 1, cv2.LINE_AA)

    # Key output info
    cv2.putText(frame, f"Key: {test_info['key_output']}", (12, h - 50),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, GRAY, 1, cv2.LINE_AA)

    # Detection status
    if status == 'waiting':
        det_text = 'DETECTED!' if detected else 'Waiting for gesture...'
        det_col  = GREEN if detected else ORANGE
        cv2.putText(frame, det_text, (12, h - 28), cv2.FONT_HERSHEY_SIMPLEX, 0.5, det_col, 1, cv2.LINE_AA)

        # Progress bar
        bar_x, bar_y, bar_w, bar_h = 12, h - 18, w - 24, 12
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), GRAY, 1)
        fill_w = int(bar_w * hold_progress)
        if fill_w > 0:
            col = GREEN if hold_progress >= 1.0 else CYAN
            cv2.rectangle(frame, (bar_x + 1, bar_y + 1), (bar_x + fill_w, bar_y + bar_h - 1), col, -1)

    elif status == 'pass':
        cv2.putText(frame, 'PASS!', (w // 2 - 40, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 1.2, GREEN, 3, cv2.LINE_AA)

    elif status == 'skip':
        cv2.putText(frame, 'SKIPPED', (w // 2 - 60, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 1.0, ORANGE, 2, cv2.LINE_AA)


# Ã¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€Â
#  MAIN TEST RUNNER
# Ã¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€ÂÃ¢â€Â

def main():
    backend = cv2.CAP_DSHOW if IS_WIN else 0
    cap = cv2.VideoCapture(0, backend)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        print('[ERROR] Cannot open camera.')
        return

    win = 'Gesture Test'
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win, 640, 480)
    cv2.setWindowProperty(win, cv2.WND_PROP_TOPMOST, 1)

    results = []  # list of (test_name, 'PASS' or 'SKIP')
    total = len(TESTS)

    print()
    print('=' * 50)
    print('   GESTURE TEST SUITE')
    print('   Hold each gesture for 2 seconds to PASS.')
    print('   Press S to skip a test, Q to quit.')
    print('=' * 50)
    print()

    for idx, test_info in enumerate(TESTS):
        print(f'  TEST {idx+1}/{total}: {test_info["name"]}')
        print(f'    -> {test_info["instruction"].replace(chr(10), " | ")}')
        print(f'    -> Will send: {test_info["key_output"]}')
        print(f'    Waiting...', end='', flush=True)

        hold_start = 0.0
        status = 'waiting'
        show_result_until = 0.0

        while True:
            ret, raw = cap.read()
            if not ret:
                continue

            frame = cv2.flip(raw, 1)
            fh, fw = frame.shape[:2]
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            hr = hands_det.process(rgb)
            fr = face_det.process(rgb)

            # Draw hands
            if hr.multi_hand_landmarks:
                for hlm in hr.multi_hand_landmarks:
                    draw_hand(frame, hlm, fw, fh)

            # Draw face dots
            if fr.multi_face_landmarks:
                fl = fr.multi_face_landmarks[0].landmark
                for i in (33, 263, 1, 10, 152):
                    cv2.circle(frame, (int(fl[i].x*fw), int(fl[i].y*fh)), 3, YELLOW, -1)

            detected = detect_gesture(idx, hr, fr, fw, fh)
            now = time.time()

            if status == 'waiting':
                if detected:
                    if hold_start == 0:
                        hold_start = now
                    hold_progress = (now - hold_start) / HOLD_SEC
                    if hold_progress >= 1.0:
                        status = 'pass'
                        show_result_until = now + 1.5
                        results.append((test_info['name'], 'PASS'))
                        print(f'\r  TEST {idx+1}/{total}: {test_info["name"]}  -->  PASS Ã¢Å“â€œ')
                else:
                    hold_start = 0
                    hold_progress = 0.0
            elif status in ('pass', 'skip'):
                hold_progress = 1.0 if status == 'pass' else 0.0
                if now > show_result_until:
                    break

            draw_test_overlay(frame, idx, total, test_info, detected, hold_progress, status)
            cv2.imshow(win, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('s'):
                status = 'skip'
                show_result_until = now + 1.0
                results.append((test_info['name'], 'SKIP'))
                print(f'\r  TEST {idx+1}/{total}: {test_info["name"]}  -->  SKIPPED')
            elif key == ord('q'):
                results.append((test_info['name'], 'QUIT'))
                print(f'\r  TEST {idx+1}/{total}: {test_info["name"]}  -->  QUIT')
                break

        if results and results[-1][1] == 'QUIT':
            break

    # Ã¢â€â‚¬Ã¢â€â‚¬ Summary Ã¢â€â‚¬Ã¢â€â‚¬
    print()
    print('=' * 50)
    print('   RESULTS')
    print('=' * 50)
    passed = 0
    for name, result in results:
        icon = 'Ã¢Å“â€œ' if result == 'PASS' else ('Ã¢â€”â€¹' if result == 'SKIP' else 'Ã¢Å“â€”')
        color = 'PASS' if result == 'PASS' else result
        print(f'    {icon}  {name:.<30s} {color}')
        if result == 'PASS':
            passed += 1

    remaining = total - len(results)
    for i in range(len(results), total):
        print(f'    -  {TESTS[i]["name"]:.<30s} NOT TESTED')

    print()
    print(f'   {passed}/{total} passed')
    if passed == total:
        print('   ALL GESTURES WORKING! Ready to play.')
        print('   Run:  python main.py')
    elif passed >= 5:
        print('   Most gestures working. You can try the game!')
    else:
        print('   Some gestures need adjustment. Check thresholds in main.py.')
    print('=' * 50)

    # Show summary on camera for 3 seconds
    for _ in range(90):
        ret, raw = cap.read()
        if ret:
            frame = cv2.flip(raw, 1)
            h, w = frame.shape[:2]
            ov = frame.copy()
            cv2.rectangle(ov, (0, 0), (w, h), DARK, -1)
            cv2.addWeighted(ov, 0.8, frame, 0.2, 0, frame)
            cv2.putText(frame, f'RESULTS: {passed}/{total} PASSED', (20, h//2 - 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, GREEN if passed == total else ORANGE, 2, cv2.LINE_AA)
            if passed == total:
                cv2.putText(frame, 'ALL CLEAR! Run: python main.py', (20, h//2 + 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, WHITE, 1, cv2.LINE_AA)
            cv2.imshow(win, frame)
            cv2.waitKey(33)

    # Cleanup
    hands_det.close()
    face_det.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
