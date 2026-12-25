"""
+=====================================================================+
|   Touchless AI Driving Simulator & Media Controller  v2.4           |
|   --------------------------------------------------                |
|   Cross-platform (Windows + macOS) | Python 3.9 - 3.14+ Ready       |
|   Auto-supports both legacy MediaPipe (<=0.10.21) & Tasks (0.10.30+)|
|                                                                     |
|   Profiles (Press G to cycle):                                      |
|     - FORZA HORIZON : 2-hand WASD + PWM steering | 1-hand PC/Media  |
|     - ASPHALT 9     : 2-hand + Head Drift/Nitro  | 1-hand PC/Media  |
|     - NFS PAYBACK   : 2-hand + Head Drift/Nitro  | 1-hand PC/Media  |
|     - PC MODE       : 1-hand PC/Media ONLY (No driving / No head)   |
|                                                                     |
|   1-Hand Gestures (ALL modes):                                      |
|     - Open Palm          -> Mouse Cursor                            |
|     - Fist (after palm)  -> Left Click                              |
|     - Index Point L / R  -> Prev / Next Track (1s hold)             |
|     - Thumbs Up / Down   -> Volume Up / Down (continuous)           |
|     - Peace Sign (2 fig) -> Play / Pause Media                      |
|                                                                     |
|   Keys:                                                             |
|     Q -> Quit   |   G -> Cycle Profile   |   C -> Recalibrate Head  |
+=====================================================================+
"""

import sys
import os
import subprocess
import platform
import math
import time
import threading
import ssl
import urllib.request

# =====================================================================
#  AUTO-INSTALL MISSING PACKAGES (Safety Net if pip install skipped)
# =====================================================================

def _ensure_packages():
    missing = []
    checks = [("cv2", "opencv-python>=4.8.0"),
              ("mediapipe", "mediapipe>=0.10.14"),
              ("numpy", "numpy>=1.24.0")]
    if platform.system() == "Darwin":
        checks.append(("pynput", "pynput>=1.7.0"))

    for mod, pkg in checks:
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"[SETUP] Installing missing packages: {', '.join(missing)}")
        res = subprocess.run([sys.executable, "-m", "pip", "install", *missing])
        if res.returncode != 0:
            print("[ERROR] Auto-install failed. Run: pip install -r requirements.txt")
            sys.exit(1)
        os.execv(sys.executable, [sys.executable] + sys.argv)

_ensure_packages()

import cv2
import numpy as np
import mediapipe as mp


# =====================================================================
#  PLATFORM DETECTION & INPUT LAYER (Windows + macOS)
# =====================================================================

IS_WIN = platform.system() == 'Windows'
IS_MAC = platform.system() == 'Darwin'

if IS_WIN:
    import ctypes
    _user32 = ctypes.windll.user32
    try:
        _user32.SetProcessDPIAware()
    except Exception:
        pass

    _KE_EXT   = 0x0001
    _KE_UP    = 0x0002
    _ME_LDOWN = 0x0002
    _ME_LUP   = 0x0004
    VK_MEDIA_NEXT  = 0xB0
    VK_MEDIA_PREV  = 0xB1
    VK_MEDIA_PAUSE = 0xB3
    VK_VOL_UP      = 0xAF
    VK_VOL_DOWN    = 0xAE

    VK = {
        'left': (0x25, True), 'right': (0x27, True),
        'up':   (0x26, True), 'down':  (0x28, True),
        'space':(0x20, False),'shift': (0x10, False),
        'w':(0x57,False),'s':(0x53,False),'a':(0x41,False),'d':(0x44,False),
        'tab':(0x09,False),'q':(0x51,False),'e':(0x45,False),
        'escape':(0x1B,False),'c':(0x43,False),'v':(0x56,False),
    }

    def _key_dn(key):
        if key not in VK: return
        vk, ext = VK[key]
        sc = _user32.MapVirtualKeyW(vk, 0)
        _user32.keybd_event(vk, sc, _KE_EXT if ext else 0, 0)

    def _key_up(key):
        if key not in VK: return
        vk, ext = VK[key]
        sc = _user32.MapVirtualKeyW(vk, 0)
        _user32.keybd_event(vk, sc, _KE_UP | (_KE_EXT if ext else 0), 0)

    def _mouse_move(x, y):
        _user32.SetCursorPos(int(x), int(y))

    def _mouse_click():
        _user32.mouse_event(_ME_LDOWN, 0, 0, 0, 0)
        time.sleep(0.02)
        _user32.mouse_event(_ME_LUP, 0, 0, 0, 0)

    def _get_screen_size():
        return _user32.GetSystemMetrics(0), _user32.GetSystemMetrics(1)

    def send_media(action):
        vk = VK_MEDIA_NEXT if action == 'next' else VK_MEDIA_PREV
        _user32.keybd_event(vk, 0, _KE_EXT, 0)
        time.sleep(0.02)
        _user32.keybd_event(vk, 0, _KE_EXT | _KE_UP, 0)

    def send_volume(direction):
        vk = VK_VOL_UP if direction == 'up' else VK_VOL_DOWN
        _user32.keybd_event(vk, 0, _KE_EXT, 0)
        time.sleep(0.02)
        _user32.keybd_event(vk, 0, _KE_EXT | _KE_UP, 0)

    def send_media_pause():
        _user32.keybd_event(VK_MEDIA_PAUSE, 0, _KE_EXT, 0)
        time.sleep(0.02)
        _user32.keybd_event(VK_MEDIA_PAUSE, 0, _KE_EXT | _KE_UP, 0)

elif IS_MAC:
    from pynput.keyboard import Key as PKey, Controller as KbCtrl
    from pynput.mouse import Controller as MsCtrl, Button as MsBtn
    _kb = KbCtrl()
    _ms = MsCtrl()
    _mac_perm_warned = False

    _PYNPUT = {
        'left': PKey.left, 'right': PKey.right,
        'up': PKey.up, 'down': PKey.down,
        'space': PKey.space, 'shift': PKey.shift,
        'tab': PKey.tab, 'escape': PKey.esc,
        'w':'w','s':'s','a':'a','d':'d','q':'q','e':'e','c':'c','v':'v',
    }

    def _warn_mac_perm():
        global _mac_perm_warned
        if not _mac_perm_warned:
            _mac_perm_warned = True
            print("[WARN] macOS blocked input simulation. Grant Accessibility access to "
                  "Terminal/VS Code in: System Settings -> Privacy & Security -> Accessibility")

    def _key_dn(key):
        try:
            _kb.press(_PYNPUT.get(key, key))
        except Exception:
            _warn_mac_perm()

    def _key_up(key):
        try:
            _kb.release(_PYNPUT.get(key, key))
        except Exception:
            pass

    def _mouse_move(x, y):
        try:
            _ms.position = (int(x), int(y))
        except Exception:
            _warn_mac_perm()

    def _mouse_click():
        try:
            _ms.press(MsBtn.left)
            time.sleep(0.05)
            _ms.release(MsBtn.left)
        except Exception:
            _warn_mac_perm()

    def _get_screen_size():
        try:
            import Quartz
            bounds = Quartz.CGDisplayBounds(Quartz.CGMainDisplayID())
            return int(bounds.size.width), int(bounds.size.height)
        except Exception:
            pass
        try:
            out = subprocess.check_output(
                ['system_profiler', 'SPDisplaysDataType'], text=True, timeout=5
            )
            is_retina = 'Retina' in out
            for line in out.splitlines():
                if 'Resolution' in line:
                    parts = line.split()
                    for i, p in enumerate(parts):
                        if p == 'x' and 0 < i < len(parts) - 1:
                            w, h = int(parts[i-1]), int(parts[i+1])
                            return (w // 2, h // 2) if is_retina else (w, h)
        except Exception:
            pass
        return 1440, 900

    def send_media(action):
        try:
            k = PKey.media_next if action == 'next' else PKey.media_previous
            _kb.press(k); _kb.release(k)
        except Exception:
            _warn_mac_perm()

    def send_volume(direction):
        try:
            k = PKey.media_volume_up if direction == 'up' else PKey.media_volume_down
            _kb.press(k); _kb.release(k)
        except Exception:
            delta = "+ 6" if direction == 'up' else "- 6"
            subprocess.Popen(
                ["osascript", "-e",
                 f"set volume output volume ((output volume of (get volume settings)) {delta})"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )

    def send_media_pause():
        try:
            _kb.press(PKey.media_play_pause); _kb.release(PKey.media_play_pause)
        except Exception:
            _warn_mac_perm()
else:
    print('[ERROR] Unsupported platform:', platform.system())
    sys.exit(1)


# =====================================================================
#  CONFIGURATION
# =====================================================================

PROFILES = {
    'FORZA HORIZON': {
        'steer_l': 'a',
        'steer_r': 'd',
        'drift': 'space',
        'nitro': 'shift',
        'gas': 'w',
        'brake': 's',
        'wasd_only': True,
        'pwm_steer': True,
        'pc_mode': False,
    },
    'ASPHALT 9': {
        'steer_l': 'left',
        'steer_r': 'right',
        'drift': 'down',
        'nitro': 'space',
        'gas': 'w',
        'brake': 's',
        'wasd_only': False,
        'pwm_steer': False,
        'pc_mode': False,
    },
    'NFS PAYBACK': {
        'steer_l': 'left',
        'steer_r': 'right',
        'drift': 'space',
        'nitro': 'shift',
        'gas': 'up',
        'brake': 'down',
        'wasd_only': False,
        'pwm_steer': False,
        'pc_mode': False,
    },
    'PC MODE': {
        'steer_l': None,
        'steer_r': None,
        'drift': None,
        'nitro': None,
        'gas': None,
        'brake': None,
        'wasd_only': False,
        'pwm_steer': False,
        'pc_mode': True,
    },
}

# Steering Sensitivity
STEER_DEAD_ZONE = 5
STEER_MAX_ANGLE = 32

# Head gesture
HEAD_ROLL_THRESH   = 0.025
NITRO_BURST_SEC    = 4.0

# Media gestures
MEDIA_DEBOUNCE_SEC = 1.0
POINT_X_THRESH     = 0.06
VOL_REPEAT_SEC     = 0.25
PAUSE_COOLDOWN_SEC = 1.0

# Mouse control (open palm)
MOUSE_SMOOTH   = 0.30
MOUSE_ZONE_MIN = 0.12
MOUSE_ZONE_MAX = 0.88

# Camera & display
CAM_INDEX   = 0
CAM_WIDTH   = 640
CAM_HEIGHT  = 480
PIP_WIDTH   = 400
PIP_HEIGHT  = 300
PIP_WIN     = 'AI Controller'

# Performance
TARGET_FPS          = 20
FACE_EVERY_N        = 3
MP_HANDS_COMPLEXITY = 0
MP_MIN_DETECT_CONF  = 0.60
MP_MIN_TRACK_CONF   = 0.50

MANAGED_KEYS = {'left', 'right', 'down', 'space', 'shift', 'up', 'w', 's', 'a', 'd'}

# Colour palette (BGR)
C_GREEN   = (0, 255, 100)
C_RED     = (0, 80, 255)
C_CYAN    = (255, 220, 0)
C_YELLOW  = (0, 230, 255)
C_WHITE   = (255, 255, 255)
C_GRAY    = (140, 140, 140)
C_DARK    = (30, 30, 30)
C_ORANGE  = (0, 165, 255)
C_MAGENTA = (255, 0, 180)


# =====================================================================
#  UNIVERSAL MEDIAPIPE WRAPPER (Legacy mp.solutions + Modern mp.tasks)
# =====================================================================

MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
MODEL_URLS = {
    "hand_landmarker.task": [
        "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task",
        "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
    ],
    "face_landmarker.task": [
        "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task",
        "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
    ],
}

def _load_model_bytes(filename):
    os.makedirs(MODEL_DIR, exist_ok=True)
    path = os.path.join(MODEL_DIR, filename)

    if not os.path.exists(path) or os.path.getsize(path) < 100_000:
        print(f"[INFO] Downloading {filename} (first-time setup for MediaPipe Tasks)...")
        ctx = None
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()

        downloaded = False
        for url in MODEL_URLS[filename]:
            for use_ctx in (ctx, ssl._create_unverified_context()):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, context=use_ctx, timeout=30) as resp:
                        data = resp.read()
                    if len(data) > 100_000:
                        with open(path, "wb") as f:
                            f.write(data)
                        downloaded = True
                        break
                except Exception:
                    continue
            if downloaded:
                break

        if not downloaded:
            print(f"[ERROR] Failed to download {filename}. Check internet connection.")
            sys.exit(1)
        print(f"[INFO] Saved {filename}.")

    with open(path, "rb") as f:
        return f.read()


class HandTracker:
    """Returns a list of hands; each hand is a 21-landmark list with .x, .y, .z."""
    def __init__(self):
        self._use_solutions = hasattr(mp, "solutions")
        self._last_ts = 0
        if self._use_solutions:
            self._det = mp.solutions.hands.Hands(
                static_image_mode=False,
                max_num_hands=2,
                model_complexity=MP_HANDS_COMPLEXITY,
                min_detection_confidence=MP_MIN_DETECT_CONF,
                min_tracking_confidence=MP_MIN_TRACK_CONF,
            )
        else:
            from mediapipe.tasks import python as mp_py
            from mediapipe.tasks.python import vision
            buf = _load_model_bytes("hand_landmarker.task")
            opts = vision.HandLandmarkerOptions(
                base_options=mp_py.BaseOptions(model_asset_buffer=buf),
                running_mode=vision.RunningMode.VIDEO,
                num_hands=2,
                min_hand_detection_confidence=MP_MIN_DETECT_CONF,
                min_hand_presence_confidence=MP_MIN_TRACK_CONF,
                min_tracking_confidence=MP_MIN_TRACK_CONF,
            )
            self._det = vision.HandLandmarker.create_from_options(opts)

    def process(self, rgb):
        if self._use_solutions:
            res = self._det.process(rgb)
            if not res.multi_hand_landmarks:
                return []
            return [h.landmark for h in res.multi_hand_landmarks]
        else:
            self._last_ts = max(self._last_ts + 1, int(time.monotonic() * 1000))
            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
            res = self._det.detect_for_video(mp_img, self._last_ts)
            return list(res.hand_landmarks) if res.hand_landmarks else []

    def close(self):
        self._det.close()


class FaceTracker:
    """Returns a single face landmark list (468 or 478 points) or None."""
    def __init__(self):
        self._use_solutions = hasattr(mp, "solutions")
        self._last_ts = 0
        if self._use_solutions:
            self._det = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=False,
                max_num_faces=1,
                refine_landmarks=False,
                min_detection_confidence=MP_MIN_DETECT_CONF,
                min_tracking_confidence=MP_MIN_TRACK_CONF,
            )
        else:
            from mediapipe.tasks import python as mp_py
            from mediapipe.tasks.python import vision
            buf = _load_model_bytes("face_landmarker.task")
            opts = vision.FaceLandmarkerOptions(
                base_options=mp_py.BaseOptions(model_asset_buffer=buf),
                running_mode=vision.RunningMode.VIDEO,
                num_faces=1,
                min_face_detection_confidence=MP_MIN_DETECT_CONF,
                min_face_presence_confidence=MP_MIN_TRACK_CONF,
                min_tracking_confidence=MP_MIN_TRACK_CONF,
            )
            self._det = vision.FaceLandmarker.create_from_options(opts)

    def process(self, rgb):
        if self._use_solutions:
            res = self._det.process(rgb)
            if not res.multi_face_landmarks:
                return None
            return res.multi_face_landmarks[0].landmark
        else:
            self._last_ts = max(self._last_ts + 1, int(time.monotonic() * 1000))
            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
            res = self._det.detect_for_video(mp_img, self._last_ts)
            return res.face_landmarks[0] if res.face_landmarks else None

    def close(self):
        self._det.close()


# =====================================================================
#  THREADED CAMERA READER
# =====================================================================

class CameraReader:
    def __init__(self, index=0, width=640, height=480):
        preferred = cv2.CAP_DSHOW if IS_WIN else (cv2.CAP_AVFOUNDATION if IS_MAC else 0)
        self.cap = cv2.VideoCapture(index, preferred)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(index)

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        try:
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass

        self._frame = None
        self._new   = False
        self._lock  = threading.Lock()
        self._alive = True
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()

    def _loop(self):
        while self._alive:
            ok, f = self.cap.read()
            if ok:
                with self._lock:
                    self._frame = f
                    self._new   = True
            else:
                time.sleep(0.005)

    def read(self):
        with self._lock:
            n = self._new
            self._new = False
            return self._frame, n

    def release(self):
        self._alive = False
        self._t.join(timeout=2)
        self.cap.release()

    @property
    def is_opened(self):
        return self.cap.isOpened()


# =====================================================================
#  KEY STATE MANAGER & MULTI-LEVEL PWM STEERING
# =====================================================================

class KeyState:
    def __init__(self):
        self._held = set()
        self._lock = threading.Lock()

    def apply(self, desired):
        with self._lock:
            for k in desired - self._held:
                _key_dn(k)
            for k in self._held - desired:
                _key_up(k)
            self._held = set(desired)

    def release_all(self):
        with self._lock:
            for k in list(self._held):
                _key_up(k)
            self._held.clear()


class PwmSteering:
    def __init__(self, cycle_period=0.08):
        self.lock = threading.Lock()
        self.active_key = None
        self.duty_cycle = 0.0
        self.cycle_period = cycle_period
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def set_steering(self, key, ratio):
        with self.lock:
            prev_key = self.active_key
            if not key or ratio <= 0.0:
                self.active_key = None
                self.duty_cycle = 0.0
                if prev_key:
                    _key_up(prev_key)
            else:
                if prev_key and prev_key != key:
                    _key_up(prev_key)
                self.active_key = key
                self.duty_cycle = max(0.0, min(1.0, ratio))

    def _loop(self):
        while self.running:
            with self.lock:
                key = self.active_key
                duty = self.duty_cycle

            if not key or duty <= 0.0:
                time.sleep(0.01)
                continue

            if duty >= 0.85:
                _key_dn(key)
                time.sleep(0.02)
                continue

            on_time = max(0.018, self.cycle_period * duty)
            off_time = max(0.014, self.cycle_period * (1.0 - duty))

            _key_dn(key)
            t_end = time.time() + on_time
            while time.time() < t_end and self.running:
                with self.lock:
                    if self.active_key != key:
                        break
                time.sleep(0.003)

            _key_up(key)
            t_end = time.time() + off_time
            while time.time() < t_end and self.running:
                with self.lock:
                    if self.active_key != key:
                        break
                time.sleep(0.003)

    def release_all(self):
        with self.lock:
            if self.active_key:
                _key_up(self.active_key)
                self.active_key = None
                self.duty_cycle = 0.0

    def stop(self):
        self.running = False
        self.release_all()


# =====================================================================
#  MEDIA DEBOUNCE
# =====================================================================

class MediaDebounce:
    def __init__(self, dur=MEDIA_DEBOUNCE_SEC):
        self.dur = dur
        self.gesture = None
        self._start = 0.0
        self._done  = False
        self._flash = 0.0
        self.ring_center = (0, 0)

    def update(self, detected):
        now = time.time()
        if detected is None:
            self.gesture = None; self._start = 0; self._done = False
            return None
        if detected != self.gesture:
            self.gesture = detected; self._start = now; self._done = False
            return None
        if not self._done and (now - self._start) >= self.dur:
            self._done = True; self._flash = now + 0.4
            return self.gesture
        return None

    @property
    def progress(self):
        if not self.gesture or not self._start: return 0.0
        return min((time.time() - self._start) / self.dur, 1.0)

    @property
    def is_flashing(self):
        return time.time() < self._flash


# =====================================================================
#  DETECTION HELPERS
# =====================================================================

def steering_angle(lw, rw):
    return math.degrees(math.atan2(rw.y - lw.y, rw.x - lw.x))

def finger_up(lm, tip, pip):
    return lm[tip].y < lm[pip].y

def pointing_direction(lm):
    if not finger_up(lm, 8, 6):   return None
    if finger_up(lm, 12, 10):     return None
    if finger_up(lm, 16, 14):     return None
    if finger_up(lm, 20, 18):     return None
    dx = lm[8].x - lm[5].x
    if   dx >  POINT_X_THRESH: return 'next'
    elif dx < -POINT_X_THRESH: return 'prev'
    return None

def is_open_palm(lm):
    return (finger_up(lm, 8, 6) and finger_up(lm, 12, 10) and
            finger_up(lm, 16, 14) and finger_up(lm, 20, 18) and
            lm[4].y < lm[3].y)

def is_fist(lm):
    return (not finger_up(lm, 8, 6) and not finger_up(lm, 12, 10) and
            not finger_up(lm, 16, 14) and not finger_up(lm, 20, 18))

def is_peace_sign(lm):
    """Index + Middle up, Ring + Pinky curled -> Play/Pause (zero mouse conflict)."""
    return (finger_up(lm, 8, 6) and finger_up(lm, 12, 10) and
            not finger_up(lm, 16, 14) and not finger_up(lm, 20, 18))

def is_thumb_up(lm):
    """4 fingers curled + thumb extended clearly UP above index knuckle."""
    return (is_fist(lm) and lm[4].y < lm[3].y < lm[2].y and
            lm[4].y < lm[5].y - 0.05)

def is_thumb_down(lm):
    """4 fingers curled + thumb extended clearly DOWN below pinky knuckle."""
    return (is_fist(lm) and lm[4].y > lm[3].y > lm[2].y and
            lm[4].y > lm[17].y + 0.05)

def map_to_screen(val, dim):
    t = (val - MOUSE_ZONE_MIN) / (MOUSE_ZONE_MAX - MOUSE_ZONE_MIN)
    return int(max(0.0, min(1.0, t)) * dim)

def head_roll(fl):
    return fl[263].y - fl[33].y

def head_pitch_ratio(fl):
    n, c, f = fl[1], fl[152], fl[10]
    nc = math.hypot(n.x - c.x, n.y - c.y)
    nf = math.hypot(n.x - f.x, n.y - f.y)
    return nc / nf if nf > 1e-4 else 1.0


# =====================================================================
#  UI DRAWING
# =====================================================================

def draw_hud(frame, angle, mode, drift, nitro, label, fps, profile_name, baseline_pitch, steer_ratio=0.0):
    h, w = frame.shape[:2]
    is_pc_mode = PROFILES[profile_name].get('pc_mode', False)

    ov = frame.copy()
    cv2.rectangle(ov, (0, 0), (w, 54), C_DARK, -1)
    cv2.addWeighted(ov, 0.7, frame, 0.3, 0, frame)

    if mode == 'STEERING': mc = C_CYAN
    elif mode == 'PC MODE': mc = C_MAGENTA
    elif mode == 'GESTURE': mc = C_ORANGE
    else: mc = C_GRAY

    cv2.putText(frame, mode, (8, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, mc, 1, cv2.LINE_AA)
    cv2.putText(frame, f'[{profile_name}]', (w // 2 - 55, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, C_WHITE, 1, cv2.LINE_AA)
    hint = "G: Profile | Q: Quit" if is_pc_mode else "G: Profile | C: Recalibrate"
    cv2.putText(frame, hint, (w // 2 - 75, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.32, C_GRAY, 1, cv2.LINE_AA)

    if baseline_pitch is None and not is_pc_mode:
        cv2.putText(frame, "CALIBRATING HEAD...", (w // 2 - 60, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.32, C_YELLOW, 1, cv2.LINE_AA)

    if not is_pc_mode:
        atxt = f'{angle:+.0f} deg' if mode == 'STEERING' else '---'
        cv2.putText(frame, atxt, (8, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.38, C_WHITE, 1, cv2.LINE_AA)

    cv2.putText(frame, f'{fps:.0f}', (w - 30, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, C_GRAY, 1, cv2.LINE_AA)

    bx = w - 8
    if not is_pc_mode:
        if nitro:
            cv2.putText(frame, 'NIT', (bx - 40, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.45, C_YELLOW, 1, cv2.LINE_AA)
        if drift:
            cv2.putText(frame, 'DFT', (bx - 40, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.45, C_MAGENTA, 1, cv2.LINE_AA)

    if label:
        col = C_GREEN
        if 'BRAKE' in label or 'DOWN' in label:
            col = C_RED
        elif 'GAS' in label or 'UP' in label or 'PAUSE' in label:
            col = C_YELLOW
        elif 'IDLE' in label or 'IGNORED' in label:
            col = C_GRAY
        cv2.putText(frame, label, (8, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.38, col, 1, cv2.LINE_AA)

    if not is_pc_mode:
        cx, cy, r = w // 2, h - 30, 18
        cv2.circle(frame, (cx, cy), r, C_GRAY, 1, cv2.LINE_AA)
        rad = math.radians(-angle)
        ex = int(cx + r * math.sin(rad))
        ey = int(cy - r * math.cos(rad))
        lc = C_GREEN if abs(angle) <= STEER_DEAD_ZONE else (C_YELLOW if abs(angle) < 20 else C_RED)
        cv2.line(frame, (cx, cy), (ex, ey), lc, 2, cv2.LINE_AA)

        if mode == 'STEERING' and steer_ratio > 0.0:
            bar_w, bar_h = 90, 6
            bx, by = w // 2 - bar_w // 2, h - 7
            cv2.rectangle(frame, (bx, by), (bx + bar_w, by + bar_h), C_DARK, -1)
            cv2.rectangle(frame, (bx, by), (bx + bar_w, by + bar_h), C_GRAY, 1)
            mid = bx + bar_w // 2
            fill_len = int((bar_w // 2) * steer_ratio)
            meter_col = C_CYAN if steer_ratio < 0.85 else C_RED
            if angle < 0:
                cv2.rectangle(frame, (mid - fill_len, by + 1), (mid, by + bar_h - 1), meter_col, -1)
            else:
                cv2.rectangle(frame, (mid, by + 1), (mid + fill_len, by + bar_h - 1), meter_col, -1)


def draw_ring(frame, centre, progress, flash):
    R = 22
    if flash:
        cv2.circle(frame, centre, R, C_GREEN, 3, cv2.LINE_AA)
    else:
        cv2.circle(frame, centre, R, C_GRAY, 1, cv2.LINE_AA)
        if progress > 0:
            cv2.ellipse(frame, centre, (R, R), -90, 0, int(360 * progress), C_CYAN, 3, cv2.LINE_AA)


_HC = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
       (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),
       (13,17),(17,18),(18,19),(19,20),(0,17)]

def draw_hand(frame, lm_list, w, h, col=C_GREEN):
    pts = [(int(l.x * w), int(l.y * h)) for l in lm_list]
    for a, b in _HC:
        cv2.line(frame, pts[a], pts[b], col, 1, cv2.LINE_AA)


# =====================================================================
#  MAIN
# =====================================================================

def main():
    hands_det = HandTracker()
    face_det  = FaceTracker()

    cam = CameraReader(CAM_INDEX, CAM_WIDTH, CAM_HEIGHT)
    if not cam.is_opened:
        print('[ERROR] Cannot open camera.')
        if IS_MAC:
            print('[FIX] macOS: Allow Camera access for Terminal/VS Code in '
                  'System Settings -> Privacy & Security -> Camera.')
        return

    scr_w, scr_h = _get_screen_size()
    keys         = KeyState()
    pwm_steering = PwmSteering()
    media        = MediaDebounce()

    cv2.namedWindow(PIP_WIN, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(PIP_WIN, PIP_WIDTH, PIP_HEIGHT)
    try:
        cv2.setWindowProperty(PIP_WIN, cv2.WND_PROP_TOPMOST, 1)
    except Exception:
        pass
    cv2.moveWindow(PIP_WIN, 40, 40)

    angle       = 0.0
    steer_ratio = 0.0
    mode        = 'IDLE'
    drift_on    = False
    nitro_on    = False
    label       = ''
    fps         = 0.0

    baseline_pitch  = None
    nitro_end_time  = 0.0
    mouse_sx        = 0.5
    mouse_sy        = 0.5
    palm_active     = False
    was_fist        = False
    last_vol_time   = 0.0
    last_pause_time = 0.0
    frame_num       = 0
    prev_time       = time.time()
    min_dt          = 1.0 / TARGET_FPS

    c_drift_on  = False
    c_nitro_on  = False
    c_drift_dir = None

    active_profile = 'FORZA HORIZON'
    profile_names  = list(PROFILES.keys())

    backend_lbl = 'Solutions' if hands_det._use_solutions else 'Tasks'
    plat_label  = 'Win' if IS_WIN else 'Mac'
    print(f'+-----------------------------------------------+')
    print(f'|  AI Controller v2.4   [{plat_label} | {backend_lbl:<9}]       |')
    print(f'|  Profile: {active_profile:<35}|')
    print(f'|  Q -> Quit  |  G -> Profile  |  C -> Calibrate|')
    print(f'+-----------------------------------------------+')

    def run_one_hand_gestures(hand_lm, frame, fw, fh, now):
        nonlocal mouse_sx, mouse_sy, palm_active, was_fist, last_vol_time, last_pause_time
        if is_open_palm(hand_lm):
            palm_active = True
            was_fist = False
            media.update(None)
            raw_x, raw_y = hand_lm[9].x, hand_lm[9].y
            mouse_sx = mouse_sx * MOUSE_SMOOTH + raw_x * (1 - MOUSE_SMOOTH)
            mouse_sy = mouse_sy * MOUSE_SMOOTH + raw_y * (1 - MOUSE_SMOOTH)
            mx = map_to_screen(mouse_sx, scr_w)
            my = map_to_screen(mouse_sy, scr_h)
            _mouse_move(mx, my)
            dot = (int(mouse_sx * fw), int(mouse_sy * fh))
            cv2.circle(frame, dot, 8, C_MAGENTA, -1, cv2.LINE_AA)
            cv2.circle(frame, dot, 10, C_WHITE, 1, cv2.LINE_AA)
            return f'MOUSE ({mx},{my})'

        elif is_thumb_up(hand_lm):
            palm_active = False
            was_fist = False
            media.update(None)
            if (now - last_vol_time) >= VOL_REPEAT_SEC:
                send_volume('up')
                last_vol_time = now
            return 'VOLUME UP'

        elif is_thumb_down(hand_lm):
            palm_active = False
            was_fist = False
            media.update(None)
            if (now - last_vol_time) >= VOL_REPEAT_SEC:
                send_volume('down')
                last_vol_time = now
            return 'VOLUME DOWN'

        elif is_peace_sign(hand_lm):
            palm_active = False
            was_fist = False
            media.update(None)
            if (now - last_pause_time) >= PAUSE_COOLDOWN_SEC:
                send_media_pause()
                last_pause_time = now
                return 'PLAY / PAUSE [OK]'
            return 'PLAY / PAUSE'

        elif palm_active and is_fist(hand_lm):
            media.update(None)
            if not was_fist:
                _mouse_click()
                lbl = 'MOUSE [CLICK!]'
            else:
                lbl = 'MOUSE [FIST]'
            was_fist = True
            return lbl

        else:
            palm_active = False
            was_fist = False
            pointing  = pointing_direction(hand_lm)
            triggered = media.update(pointing)

            if   pointing == 'next': lbl = 'POINT R -> Next'
            elif pointing == 'prev': lbl = 'POINT L -> Prev'
            else: lbl = 'GESTURE'

            wrist = hand_lm[0]
            media.ring_center = (int(wrist.x * fw), int(wrist.y * fh) - 40)
            if pointing and media.progress > 0:
                draw_ring(frame, media.ring_center, media.progress, media.is_flashing)
            elif media.is_flashing:
                draw_ring(frame, media.ring_center, 1.0, True)

            if   triggered == 'next': send_media('next'); lbl = 'NEXT [OK]'
            elif triggered == 'prev': send_media('prev'); lbl = 'PREV [OK]'
            return lbl

    try:
        while True:
            now = time.time()
            dt  = now - prev_time
            if dt < min_dt:
                time.sleep(min_dt - dt)
                now = time.time()
                dt  = now - prev_time
            fps = 0.9 * fps + 0.1 * (1.0 / dt) if dt > 0 else fps
            prev_time = now

            raw, is_new = cam.read()
            if raw is None:
                if cv2.waitKey(10) & 0xFF == ord('q'):
                    break
                continue

            k = cv2.waitKey(1) & 0xFF
            if k == ord('q'):
                break
            elif k == ord('g'):
                idx = (profile_names.index(active_profile) + 1) % len(profile_names)
                active_profile = profile_names[idx]
                keys.release_all()
                pwm_steering.release_all()
                nitro_end_time = 0.0
                c_drift_on = c_nitro_on = False
                c_drift_dir = None
                palm_active = was_fist = False
                media.update(None)
                print(f'[INFO] Switched profile to: {active_profile}')
            elif k == ord('c'):
                baseline_pitch = None
                print('[INFO] Head baseline recalibrating...')

            if not is_new:
                continue

            frame = cv2.flip(raw, 1)
            fh, fw = frame.shape[:2]
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_num += 1

            p_keys     = PROFILES[active_profile]
            is_pc_mode = p_keys.get('pc_mode', False)
            wasd_only  = p_keys.get('wasd_only', False)
            use_pwm    = p_keys.get('pwm_steer', False)

            hands_list = hands_det.process(rgb)
            n_hands = len(hands_list)
            left_lm = right_lm = None

            if n_hands >= 2:
                h_a, h_b = hands_list[0], hands_list[1]
                if h_a[0].x < h_b[0].x:
                    left_lm, right_lm = h_a, h_b
                else:
                    left_lm, right_lm = h_b, h_a
                draw_hand(frame, left_lm, fw, fh, C_GRAY if is_pc_mode else C_CYAN)
                draw_hand(frame, right_lm, fw, fh, C_GRAY if is_pc_mode else C_GREEN)
            elif n_hands == 1:
                left_lm = hands_list[0]
                draw_hand(frame, left_lm, fw, fh, C_GREEN)

            # Face tracking: completely disabled in PC MODE
            if is_pc_mode:
                c_drift_on = c_nitro_on = False
                c_drift_dir = None
                drift_on = nitro_on = False
                drift_dir = None
            else:
                if frame_num % FACE_EVERY_N == 0:
                    fl = face_det.process(rgb)
                    c_drift_on  = False
                    c_nitro_on  = False
                    c_drift_dir = None

                    if fl is not None:
                        roll = head_roll(fl)
                        if   roll < -HEAD_ROLL_THRESH: c_drift_on, c_drift_dir = True, 'left'
                        elif roll >  HEAD_ROLL_THRESH: c_drift_on, c_drift_dir = True, 'right'

                        pr = head_pitch_ratio(fl)
                        if baseline_pitch is None:
                            baseline_pitch = pr
                            print(f"[INFO] Head pitch calibrated to: {baseline_pitch:.3f}")

                        if now < nitro_end_time:
                            c_nitro_on = True
                        elif pr < (baseline_pitch * 0.88):
                            c_nitro_on = True
                            nitro_end_time = now + NITRO_BURST_SEC

                        for idx_lm in (33, 263, 1):
                            cv2.circle(frame, (int(fl[idx_lm].x * fw), int(fl[idx_lm].y * fh)),
                                       2, C_YELLOW, -1, cv2.LINE_AA)

                drift_on  = c_drift_on
                nitro_on  = c_nitro_on or (now < nitro_end_time)
                drift_dir = c_drift_dir

            desired     = set()
            label       = ''
            steer_ratio = 0.0

            # ==========================================
            # PC MODE (1-hand gestures ONLY; no driving / no head)
            # ==========================================
            if is_pc_mode:
                pwm_steering.release_all()
                mode  = 'PC MODE'
                angle = 0.0

                if n_hands == 1:
                    label = run_one_hand_gestures(left_lm, frame, fw, fh, now)
                else:
                    palm_active = False
                    was_fist = False
                    media.update(None)
                    label = '2 HANDS IGNORED (USE 1 HAND)' if n_hands >= 2 else 'NO HAND (IDLE)'

            # ==========================================
            # GAME MODES (Forza / Asphalt / NFS + 1-hand PC/Media)
            # ==========================================
            else:
                k_steer_l = p_keys['steer_l']
                k_steer_r = p_keys['steer_r']
                k_drift   = p_keys.get('drift', 'space')
                k_nitro   = p_keys.get('nitro', 'shift')
                k_gas     = p_keys['gas']
                k_brake   = p_keys.get('brake', 's')

                if n_hands == 2 and left_lm and right_lm:
                    mode = 'STEERING'
                    palm_active = False
                    was_fist = False
                    media.update(None)
                    angle = steering_angle(left_lm[0], right_lm[0])

                    steer_key = None
                    if abs(angle) > STEER_DEAD_ZONE:
                        steer_ratio = min(1.0, (abs(angle) - STEER_DEAD_ZONE) / (STEER_MAX_ANGLE - STEER_DEAD_ZONE))
                        pct = int(steer_ratio * 100)
                        if angle < -STEER_DEAD_ZONE:
                            steer_key = k_steer_l
                            label = f'LEFT {pct}%'
                        else:
                            steer_key = k_steer_r
                            label = f'RIGHT {pct}%'
                    else:
                        label = 'NEUTRAL'

                    if use_pwm:
                        pwm_steering.set_steering(steer_key, steer_ratio)
                    else:
                        pwm_steering.release_all()
                        if steer_key:
                            desired.add(steer_key)

                    if is_fist(left_lm) and is_fist(right_lm):
                        desired.add(k_gas)
                        label += f' +GAS[{k_gas.upper()}]'
                    elif is_open_palm(left_lm) and is_open_palm(right_lm):
                        desired.add(k_brake)
                        label += f' +BRAKE[{k_brake.upper()}]'

                    if not wasd_only:
                        if drift_on:
                            desired.discard(k_steer_l); desired.discard(k_steer_r)
                            desired.add(k_drift)
                            if   drift_dir == 'left':  desired.add(k_steer_l);  label = 'DRIFT L'
                            elif drift_dir == 'right': desired.add(k_steer_r); label = 'DRIFT R'
                        if nitro_on:
                            desired.add(k_nitro); label += ' +NIT'

                elif n_hands == 1:
                    # 1-hand mouse & media gestures work in ALL game modes (including Forza)
                    pwm_steering.release_all()
                    mode  = 'GESTURE'
                    angle = 0.0
                    label = run_one_hand_gestures(left_lm, frame, fw, fh, now)

                else:
                    mode  = 'IDLE'
                    angle = 0.0
                    palm_active = False
                    was_fist = False
                    media.update(None)
                    pwm_steering.release_all()
                    if wasd_only:
                        label = 'NO HANDS (IDLE)'
                    else:
                        if drift_on:
                            desired.add(k_drift)
                            if   drift_dir == 'left':  desired.add(k_steer_l);  label = 'DRIFT L'
                            elif drift_dir == 'right': desired.add(k_steer_r); label = 'DRIFT R'
                        if nitro_on:
                            desired.add(k_nitro)
                            label = (label + ' +NIT') if label else 'NIT'

            keys.apply(desired & MANAGED_KEYS)
            draw_hud(frame, angle, mode, drift_on, nitro_on, label, fps, active_profile, baseline_pitch, steer_ratio)

            if fw != PIP_WIDTH or fh != PIP_HEIGHT:
                small = cv2.resize(frame, (PIP_WIDTH, PIP_HEIGHT), interpolation=cv2.INTER_LINEAR)
            else:
                small = frame
            cv2.imshow(PIP_WIN, small)

    except KeyboardInterrupt:
        print('\n[INFO] Interrupted.')
    finally:
        print('[INFO] Releasing keys & cleaning up ...')
        keys.release_all()
        pwm_steering.stop()
        hands_det.close()
        face_det.close()
        cam.release()
        cv2.destroyAllWindows()
        print('[INFO] Done.')

if __name__ == '__main__':
    main()
