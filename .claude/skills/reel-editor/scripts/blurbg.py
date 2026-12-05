# Sfondo sfocato tipo "ritratto": segmentazione persona (MediaPipe selfie_multiclass) + blur del fondo.
import sys, subprocess, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
src, dst, model = sys.argv[1], sys.argv[2], sys.argv[3]
sigma = float(sys.argv[4]) if len(sys.argv) > 4 else 14
lim = float(sys.argv[5]) if len(sys.argv) > 5 else 0
W, H = 1080, 1920
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=BaseOptions(model_asset_path=model), output_confidence_masks=True,
    running_mode=vision.RunningMode.VIDEO))
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src] + (['-t', str(lim)] if lim else []) +
    ['-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30',
    '-i', '-', '-i', src, '-map', '0:v', '-map', '1:a', '-shortest', '-c:v', 'libx264', '-preset', 'fast', '-crf', '14',
    '-pix_fmt', 'yuv420p', '-c:a', 'copy', dst], stdin=subprocess.PIPE)
prev = None; i = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    r = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(f)), int(i * 1000 / 30))
    m = 1.0 - r.confidence_masks[0].numpy_view()          # classe 0 = sfondo
    m = cv2.resize(m.astype(np.float32), (W // 4, H // 4))
    prev = m if prev is None else 0.6 * m + 0.4 * prev      # stabilità nel tempo
    mm = np.clip((prev - 0.35) / 0.3, 0, 1)
    mm = cv2.GaussianBlur(mm, (0, 0), 2.0)
    mm = cv2.resize(mm, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    small = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bg = cv2.resize(cv2.GaussianBlur(small, (0, 0), sigma / 4), (W, H), interpolation=cv2.INTER_LINEAR)
    out = (f * mm + bg * (1 - mm)).astype(np.uint8)
    enc.stdin.write(out.tobytes()); i += 1
enc.stdin.close(); enc.wait(); seg.close(); print(dst, i, "frame")
