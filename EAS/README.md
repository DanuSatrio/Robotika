# EAS Robotika: AI untuk Kendali (Robot BNU Gen 2 + YOLOv8n)

Robot ESP32 digerakkan berdasarkan objek yang dideteksi kamera. Model YOLOv8n di-fine-tune
pada dataset buatan sendiri dengan 2 kelas: `parfum` dan `tumbler`.

## Isi folder
- `project/`: firmware ESP32, script Python, dataset, bobot model, hasil training
- `paper/`: draft paper (DOCX dan PDF)
- `video/`: video demo

## Cara menjalankan (dari folder `project`)
1. `pip install -r requirements.txt`
2. Upload `Robot/Robot.ino` ke ESP32 (board package esp32 versi 2.x).
3. Tes tanpa robot: `python scripts/03_robot_yolo.py --model weights/best.pt --no-serial`
4. Dengan robot: `python scripts/03_robot_yolo.py --model weights/best.pt --port COM5`

## Logika kendali
| Kondisi | Aksi |
|---|---|
| Tidak ada objek | maju |
| Objek terdeteksi, masih jauh (luas kotak < 0,25 frame) | maju |
| Tumbler dekat | berhenti |
| Parfum dekat | belok kiri |

## Training
YOLOv8n, 150 epoch, ukuran 640, batch 4, 49 citra latih, 5 validasi, 6 uji.
Hasil validasi ada di `project/results/`. Angka tersebut berasal dari data yang sangat kecil.
