"""
Kendali robot BNU Gen 2 (ESP32) berbasis deteksi objek YOLO (model hasil training sendiri).

Logika kendali (AI untuk Kendali):
  - Tidak ada objek terdeteksi      -> SEARCH_CMD (default: maju)
  - Objek terdeteksi tapi masih jauh -> maju (mendekat)
  - Objek terdeteksi dan sudah dekat -> jalankan aturan di RULES sesuai kelasnya
"Dekat" = luas bounding box >= --near (rasio terhadap luas frame).

Perintah serial ke ESP32 (sesuai Robot/Robot.ino):
    '1' maju | '2' belok kiri | '3' belok kanan | '4' mundur | '0' berhenti

Contoh:
    python scripts/03_robot_yolo.py --model best.pt --port COM5
    python scripts/03_robot_yolo.py --model best.pt --no-serial --record demo.mp4   # tes tanpa robot
Tekan 'q' pada jendela kamera untuk keluar (robot dihentikan otomatis).
"""
import argparse
import time

import cv2

# ====== EDIT BAGIAN INI SESUAI KELAS DATASETMU ======
RULES = {
    "tumbler": "0",   # dekat tumbler -> berhenti
    "parfum": "2",    # dekat parfum  -> belok kiri
}
APPROACH_CMD = "1"   # objek terdeteksi tapi jauh -> maju
SEARCH_CMD = "1"     # tidak ada objek -> maju
# =====================================================

CMD_NAME = {"0": "STOP", "1": "MAJU", "2": "KIRI", "3": "KANAN", "4": "MUNDUR"}


def decide(dets, frame_w, frame_h, near_ratio):
    """dets: list of (class_name, conf, (x1, y1, x2, y2)). Return (cmd, target_name | None)."""
    if not dets:
        return SEARCH_CMD, None
    # ambil objek dengan bounding box terbesar (paling dekat)
    name, conf, (x1, y1, x2, y2) = max(dets, key=lambda d: (d[2][2] - d[2][0]) * (d[2][3] - d[2][1]))
    ratio = ((x2 - x1) * (y2 - y1)) / float(frame_w * frame_h)
    if ratio >= near_ratio and name in RULES:
        return RULES[name], name
    return APPROACH_CMD, name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="best.pt")
    ap.add_argument("--port", default="COM5")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--cam", type=int, default=0)
    ap.add_argument("--conf", type=float, default=0.5)
    ap.add_argument("--near", type=float, default=0.25, help="ambang luas bbox (0-1) dianggap dekat")
    ap.add_argument("--no-serial", action="store_true", help="tes tanpa robot (hanya tampilkan perintah)")
    ap.add_argument("--record", default="", help="simpan video demo, mis. demo.mp4")
    a = ap.parse_args()

    from ultralytics import YOLO
    model = YOLO(a.model)
    names = model.names
    for k in RULES:
        if k not in names.values():
            print(f"[PERINGATAN] kelas '{k}' di RULES tidak ada di model. Kelas model: {list(names.values())}")

    ser = None
    if not a.no_serial:
        import serial
        try:
            ser = serial.Serial(a.port, a.baud, timeout=1)
            time.sleep(2)  # ESP32 reset saat port dibuka
            print(f"Terhubung ke {a.port} @ {a.baud}")
        except Exception as e:
            raise SystemExit(f"Gagal membuka port {a.port}: {e}")

    def send(cmd):
        if ser:
            ser.write(cmd.encode())

    cap = cv2.VideoCapture(a.cam)
    cap.set(3, 640)
    cap.set(4, 480)
    if not cap.isOpened():
        send("0")
        raise SystemExit("Kamera tidak bisa dibuka.")

    writer = None
    last_sent, last_time = None, 0.0
    pending, pending_n = None, 0
    STABLE_FRAMES = 3   # perintah baru dikirim setelah muncul 3 frame berturut-turut (anti-goyang)
    t_prev = time.time()

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                send("0")  # fail-safe
                break
            h, w = frame.shape[:2]
            r = model.predict(frame, conf=a.conf, verbose=False)[0]

            dets = []
            for b in r.boxes:
                x1, y1, x2, y2 = map(int, b.xyxy[0])
                dets.append((names[int(b.cls[0])], float(b.conf[0]), (x1, y1, x2, y2)))
                cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 255), 2)
                cv2.putText(frame, f"{names[int(b.cls[0])]} {float(b.conf[0]):.2f}", (x1, max(15, y1 - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)

            cmd, target = decide(dets, w, h, a.near)

            # debounce
            if cmd == pending:
                pending_n += 1
            else:
                pending, pending_n = cmd, 1
            now = time.time()
            if pending_n >= STABLE_FRAMES and (cmd != last_sent or now - last_time > 0.5):
                send(cmd)
                if cmd != last_sent:
                    print(f"{time.strftime('%H:%M:%S')}  target={target}  -> {cmd} ({CMD_NAME[cmd]})")
                last_sent, last_time = cmd, now

            fps = 1.0 / max(now - t_prev, 1e-6)
            t_prev = now
            cv2.putText(frame, f"CMD: {CMD_NAME.get(last_sent, '-')}  FPS: {fps:.1f}", (10, 25),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            if a.record:
                if writer is None:
                    writer = cv2.VideoWriter(a.record, cv2.VideoWriter_fourcc(*"mp4v"), 15, (w, h))
                writer.write(frame)

            cv2.imshow("Robot YOLO (q = keluar)", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        send("0")  # selalu hentikan robot saat keluar
        cap.release()
        if writer:
            writer.release()
        if ser:
            ser.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
