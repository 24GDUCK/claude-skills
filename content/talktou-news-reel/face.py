"""Find the main character's face so every crop keeps it in frame."""
from pathlib import Path
import os
os.environ.setdefault('OPENCV_LOG_LEVEL', 'ERROR')
import cv2
import numpy as np

MODEL = Path(__file__).resolve().parent / 'models' / 'yunet.onnx'
VIDEO_EXT = {'.mp4', '.mov', '.webm', '.mkv', '.m4v'}


def frames(src, start=0.0, dur=0.0, n=7):
    if Path(src).suffix.lower() not in VIDEO_EXT:
        im = cv2.imdecode(np.fromfile(str(src), np.uint8), cv2.IMREAD_COLOR)
        if im is None:
            raise SystemExit(f'เปิดภาพไม่ได้: {src}')
        return [im]
    cap, out = cv2.VideoCapture(str(src)), []
    for i in range(n):
        cap.set(cv2.CAP_PROP_POS_MSEC, (start + dur * (i + 0.5) / n) * 1000)
        ok, im = cap.read()
        if ok:
            out.append(im)
    cap.release()
    return out


def faces(im):
    """[(x, y, w, h)] in source pixels, largest first"""
    h, w = im.shape[:2]
    s = min(1.0, 960 / max(h, w))
    small = cv2.resize(im, (int(w * s), int(h * s)))
    det = cv2.FaceDetectorYN.create(str(MODEL), '', (small.shape[1], small.shape[0]), 0.7)
    _, r = det.detect(small)
    return sorted(([float(v) / s for v in f[:4]] for f in (r if r is not None else [])), key=lambda f: -f[2] * f[3])


def pick(fs, who='largest'):
    if not fs:
        return None
    return fs[0] if who == 'largest' else (min if who == 'left' else max)([f for f in fs if f[2] > fs[0][2] * 0.5], key=lambda f: f[0])


def locate(src, start=0.0, dur=0.0, who='largest'):
    """median face box and the source size; box is None when no face is seen"""
    ims = frames(src, start, dur)
    if not ims:
        raise SystemExit(f'อ่านเฟรมไม่ได้ (start เกินความยาวคลิป?): {src}')
    found = [f for f in (pick(faces(im), who) for im in ims) if f]
    size = (ims[0].shape[1], ims[0].shape[0])
    return (tuple(np.median(np.array(found), axis=0)) if found else None), size


def visible(src, dur, below, min_w=0.10):
    """share of sampled frames whose main face is big enough, inside the frame and above the text"""
    ims, ok = frames(src, 0, dur), 0
    for im in ims:
        h, w = im.shape[:2]
        ok += any(f[2] >= min_w * w and f[0] >= -0.03 * w and f[0] + f[2] <= 1.03 * w and f[1] + f[3] * 0.9 <= below * h for f in faces(im))
    return ok / max(len(ims), 1)
