"""
Fine-tune YOLOv8n pada dataset sendiri, lalu simpan ringkasan metrik.

Pakai:
    python scripts/02_train.py --data dataset/data.yaml --epochs 150
Tanpa GPU: pakai --epochs 50 (lebih cepat), atau jalankan di Google Colab
(lihat scripts/train_colab.ipynb).
"""
import argparse
import json
from pathlib import Path

from ultralytics import YOLO

p = argparse.ArgumentParser()
p.add_argument("--data", default="dataset/data.yaml")
p.add_argument("--model", default="yolov8n.pt")   # bobot awal (pretrained COCO)
p.add_argument("--epochs", type=int, default=150)
p.add_argument("--imgsz", type=int, default=640)
p.add_argument("--batch", type=int, default=4)
p.add_argument("--name", default="uas_yolo")
a = p.parse_args()

model = YOLO(a.model)
model.train(
    data=a.data,
    epochs=a.epochs,
    imgsz=a.imgsz,
    batch=a.batch,
    name=a.name,
    patience=100,   # berhenti lebih awal kalau tidak membaik
    workers=2,
)

# Validasi memakai bobot terbaik (best.pt)
m = model.val()
names = m.names
summary = {
    "precision": float(m.box.mp),
    "recall": float(m.box.mr),
    "mAP50": float(m.box.map50),
    "mAP50-95": float(m.box.map),
    "per_class": {},
}
for k, ci in enumerate(m.box.ap_class_index):
    pr, rc, ap50, ap = m.box.class_result(k)
    summary["per_class"][names[int(ci)]] = {
        "precision": float(pr), "recall": float(rc),
        "mAP50": float(ap50), "mAP50-95": float(ap),
    }

save_dir = Path(model.trainer.save_dir)
out = Path("results")
out.mkdir(exist_ok=True)
(out / "metrics_summary.json").write_text(json.dumps(summary, indent=2))

print("\n=== RINGKASAN ===")
print(json.dumps(summary, indent=2))
print("\nBobot terbaik :", save_dir / "weights" / "best.pt")
print("Grafik/confusion matrix ada di:", save_dir)
print("-> Salin best.pt ke folder UAS dan pakai di scripts/03_robot_yolo.py")
