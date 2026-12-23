"""
Ambil foto dataset dari webcam.

Pakai:
    python scripts/01_collect_images.py botol kardus
        -> kelas yang diambil: botol, kardus (bebas, ganti dengan objekmu)

Kontrol (klik jendela kamera dulu):
    SPASI  = simpan 1 foto untuk kelas aktif
    N      = pindah ke kelas berikutnya
    Q      = keluar

Hasil: dataset/raw/<nama_kelas>/*.jpg
Target: 40-60 foto per kelas. Variasikan jarak, sudut, cahaya, dan latar.
"""
import os
import sys
import time

import cv2

classes = sys.argv[1:] or ["objek1", "objek2"]
cam_index = 0
out_root = os.path.join("dataset", "raw")

for c in classes:
    os.makedirs(os.path.join(out_root, c), exist_ok=True)

cap = cv2.VideoCapture(cam_index)
cap.set(3, 640)
cap.set(4, 480)
if not cap.isOpened():
    sys.exit("Kamera tidak bisa dibuka. Coba ganti cam_index di script (0/1/2).")

idx = 0
counts = {c: len(os.listdir(os.path.join(out_root, c))) for c in classes}

while True:
    ok, frame = cap.read()
    if not ok:
        break
    view = frame.copy()
    cur = classes[idx]
    cv2.putText(view, f"Kelas: {cur}  ({counts[cur]} foto)", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
    cv2.putText(view, "SPASI=simpan  N=ganti kelas  Q=keluar", (10, 465),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.imshow("Ambil dataset", view)

    key = cv2.waitKey(1) & 0xFF
    if key == ord(" "):
        path = os.path.join(out_root, cur, f"{cur}_{int(time.time() * 1000)}.jpg")
        cv2.imwrite(path, frame)  # simpan frame asli tanpa teks
        counts[cur] += 1
    elif key == ord("n"):
        idx = (idx + 1) % len(classes)
    elif key == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
print("Total foto:", counts)
