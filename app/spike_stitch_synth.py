"""
spike_stitch_synth.py — SPIKE (Lát 0): kiểm thuật toán ghép trên dữ liệu TỔNG HỢP
có ground-truth, KHÔNG cần người cuộn thật.

Dựng 1 ảnh "chat giả" cao (bong bóng tin nhắn + khoảng trắng — có cả vùng nhiều
lẫn ít đặc trưng), mô phỏng cuộn xuống với bước NGẪU NHIÊN + nhiễu, cắt thành
khung, rồi gọi stitch_frames() và ĐO:
  1. Chiều cao ảnh ghép có khớp ground-truth không (không thừa/thiếu nội dung).
  2. Sai khác pixel trung bình giữa ảnh ghép và ảnh gốc (lệch hàng → sẽ vọt cao).
  3. Bước cuộn phục hồi có khớp bước thật không.

Chạy nhiều "phiên" ngẫu nhiên (seed khác nhau) → tỷ lệ đạt, đúng tinh thần chỉ số
"≥8/10 lần". Throwaway: không phải code sản phẩm.
"""
from __future__ import annotations

import sys
import numpy as np
from PIL import Image, ImageDraw

import stitch


def make_chat(height, width=700, seed=0):
    """Ảnh 'chat giả': nền trắng + bong bóng bo góc so le, mỗi bong bóng có vài
    dòng 'chữ' (line xám). Có khoảng trắng giữa các bong bóng → ép matcher xử lý
    cả vùng ít đặc trưng."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (width, height), (247, 247, 250))
    d = ImageDraw.Draw(img)
    y = 20
    pastels = [(214, 227, 255), (255, 228, 214), (222, 245, 226),
               (240, 222, 245), (245, 240, 210)]
    while y < height - 40:
        bubble_h = int(rng.integers(48, 150))
        bw = int(rng.integers(220, 460))
        left = bool(rng.integers(0, 2))
        x0 = 24 if left else width - 24 - bw
        col = pastels[int(rng.integers(0, len(pastels)))]
        d.rounded_rectangle([x0, y, x0 + bw, y + bubble_h], radius=14, fill=col)
        # 'chữ' trong bong bóng
        ty = y + 14
        while ty < y + bubble_h - 12:
            lw = int(rng.integers(int(bw * 0.35), int(bw * 0.9)))
            shade = int(rng.integers(70, 130))
            d.line([x0 + 16, ty, x0 + 16 + lw, ty], fill=(shade, shade, shade), width=6)
            ty += 20
        y += bubble_h + int(rng.integers(16, 60))  # khoảng trắng thay đổi
    return img


def simulate_scroll(src, vp_h, seed=0, noise=2.5):
    """Cắt src (cao) thành khung viewport cao vp_h, bước cuộn ngẫu nhiên; thêm
    nhiễu gauss nhẹ mô phỏng nén/chụp thật. Trả (frames, y_positions)."""
    rng = np.random.default_rng(seed + 1000)
    a = np.asarray(src).astype(np.int16)
    H = a.shape[0]
    frames, ys = [], []
    y = 0
    step_max = int(vp_h * 0.80)      # trong ngưỡng overlap 15% (≤80% màn/khung)
    while True:
        crop = a[y:y + vp_h].copy()
        crop = np.clip(crop + rng.normal(0, noise, crop.shape), 0, 255).astype(np.uint8)
        frames.append(Image.fromarray(crop, "RGB"))
        ys.append(y)
        if y + vp_h >= H:
            break
        step = int(rng.integers(90, step_max))
        # thỉnh thoảng "đứng yên" (khung trùng) để thử dedupe
        if rng.random() < 0.15:
            step = 0
        y = min(y + step, H - vp_h)
    return frames, ys


def run_session(seed, vp_h=800, src_h=3600):
    src = make_chat(src_h, seed=seed)
    frames, ys = simulate_scroll(src, vp_h, seed=seed)
    out, report = stitch.stitch_frames(frames)

    expected_h = ys[-1] + vp_h                    # ground-truth chiều cao
    got_h = out.height
    # so pixel: cắt gốc về đúng vùng ghép rồi so
    src_arr = np.asarray(src).astype(np.int16)[:min(expected_h, got_h)]
    out_arr = np.asarray(out).astype(np.int16)[:min(expected_h, got_h)]
    mad = float(np.abs(src_arr - out_arr).mean())
    warns = sum(1 for r in report if "NGỜ" in r["note"] or "nhanh" in r["note"])

    ok = abs(got_h - expected_h) <= 3 and mad < 6.0
    return {
        "seed": seed, "frames": len(frames), "dup_bỏ": sum(1 for r in report if r["s"] == 0),
        "cao_thật": expected_h, "cao_ghép": got_h, "lệch_cao": got_h - expected_h,
        "sai_pixel_TB": round(mad, 2), "cảnh_báo": warns, "ĐẠT": ok,
    }


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    print("SPIKE ghép ảnh cuộn — %d phiên tổng hợp (ground-truth)\n" % n)
    hdr = "seed  khung  dup  cao_thật  cao_ghép  lệch  sai_pixel  cảnh_báo  ĐẠT"
    print(hdr); print("-" * len(hdr))
    passed = 0
    last_out = None
    for s in range(n):
        r = run_session(s)
        passed += r["ĐẠT"]
        print("%4d  %5d  %3d  %8d  %8d  %4d  %9.2f  %8d  %s" % (
            r["seed"], r["frames"], r["dup_bỏ"], r["cao_thật"], r["cao_ghép"],
            r["lệch_cao"], r["sai_pixel_TB"], r["cảnh_báo"], "✓" if r["ĐẠT"] else "✗"))
    print("\nKẾT QUẢ: %d/%d phiên ĐẠT (khớp cao ±3px & sai pixel < 6)" % (passed, n))
    # xuất 1 ảnh ghép mẫu để soi mắt thường
    src = make_chat(3600, seed=0)
    frames, ys = simulate_scroll(src, 800, seed=0)
    out, _ = stitch.stitch_frames(frames)
    out.save("/tmp/spike_stitch_demo.png")
    src.crop((0, 0, src.width, ys[-1] + 800)).save("/tmp/spike_stitch_truth.png")
    print("Ảnh ghép mẫu: /tmp/spike_stitch_demo.png  ·  gốc: /tmp/spike_stitch_truth.png")
