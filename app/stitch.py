"""
stitch.py — ghép các khung ảnh cuộn DỌC thành 1 ảnh dài (Mode 8 · "Chụp cuộn").

Bài toán
--------
Khi người dùng cuộn XUỐNG, nội dung dịch LÊN: khung sau F[i+1] chính là khung
trước F[i] đã trượt lên `s` pixel. ⇒ phần TRÊN của F[i+1] trùng phần DƯỚI của
F[i]; chỉ `s` hàng ĐÁY của F[i+1] là nội dung MỚI. Ghép = tìm `s` cho từng cặp
liên tiếp rồi nối phần mới vào canvas.

Cách tìm `s` (thuần numpy — không cần OpenCV)
--------------------------------------------
Rút mỗi khung thành "chữ ký hàng": xám hoá + gộp bề rộng còn K cột → ma trận
(H, K). Trượt chữ ký khung trước xuống `s` hàng, so khớp với đầu khung sau bằng
SAD (sai khác tuyệt đối trung bình). `s` cho SAD nhỏ nhất là bước cuộn.

Chỉ phụ thuộc numpy + Pillow (đều đã có trong requirements). PURE + testable:
không import Qt, không đụng màn hình — nhận list ảnh, trả 1 ảnh.
"""
from __future__ import annotations

import numpy as np


def _gray_sig(arr, k=32):
    """(H,W,3|4) uint8 → (H,k) float32: xám hoá + gộp bề rộng còn k cột."""
    a = arr[..., :3] if arr.ndim == 3 else arr
    gray = a.mean(axis=2) if a.ndim == 3 else a.astype(np.float32)
    H, W = gray.shape
    k = max(1, min(k, W))
    usable = (W // k) * k
    return gray[:, :usable].reshape(H, k, usable // k).mean(axis=2).astype(np.float32)


def best_shift(sig_prev, sig_cur, min_overlap):
    """Tìm bước cuộn giữa 2 khung.

    Trả (s, err, hit_cap): s = số hàng đáy MỚI ở khung sau; err = SAD nhỏ nhất
    (thang 0–255); hit_cap = True nếu s chạm trần tìm kiếm (cuộn quá nhanh, overlap
    < ngưỡng → có nguy cơ mất nội dung).
    """
    H = sig_prev.shape[0]
    smax = max(1, H - min_overlap)
    best_s, best_err = 1, float("inf")
    for s in range(1, smax + 1):
        ov = H - s
        d = np.abs(sig_prev[s:s + ov] - sig_cur[:ov])
        err = float(d.mean())
        if err < best_err:
            best_err, best_s = err, s
    return best_s, best_err, (best_s >= smax)


def stitch_frames(frames, k=32, min_overlap_frac=0.15,
                  err_accept=12.0, dup_shift=2):
    """Ghép list khung (PIL.Image hoặc np.ndarray, cùng bề rộng) → (PIL.Image, report).

    - min_overlap_frac: phần trăm chiều cao BẮT BUỘC chồng lấp để tin cậy (0.15 =
      chịu được cuộn tới 85% màn/khung).
    - err_accept: SAD tối đa còn coi là khớp chắc; cao hơn → gắn cờ "ghép-ngờ".
    - dup_shift: s ≤ ngưỡng này + khớp tốt → coi là khung TRÙNG (đứng yên) → bỏ.

    report: list dict mỗi khung {i, s, err, note} để soi chất lượng từng đường ghép.
    """
    from PIL import Image

    arrs = []
    for f in frames:
        a = np.asarray(f)
        if a.ndim == 2:
            a = np.stack([a, a, a], axis=-1)
        arrs.append(np.ascontiguousarray(a[..., :3]))
    if not arrs:
        raise ValueError("stitch_frames: danh sách khung rỗng")

    H, W = arrs[0].shape[:2]
    for j, a in enumerate(arrs):
        if a.shape[1] != W:
            raise ValueError("stitch_frames: khung %d khác bề rộng (%d≠%d)"
                             % (j, a.shape[1], W))
    min_overlap = max(8, int(H * min_overlap_frac))
    sigs = [_gray_sig(a, k) for a in arrs]

    canvas = arrs[0]
    report = [{"i": 0, "s": H, "err": 0.0, "note": "nền"}]
    prev = 0
    for i in range(1, len(arrs)):
        s, err, hit_cap = best_shift(sigs[prev], sigs[i], min_overlap)
        if s <= dup_shift and err < err_accept:
            report.append({"i": i, "s": 0, "err": round(err, 2), "note": "trùng→bỏ"})
            continue
        if err <= err_accept:
            note = "cảnh-báo-cuộn-nhanh" if hit_cap else "ok"
        else:
            note = "GHÉP-NGỜ(err cao)"
        canvas = np.vstack([canvas, arrs[i][H - s:H]])
        report.append({"i": i, "s": int(s), "err": round(err, 2), "note": note})
        prev = i

    return Image.fromarray(canvas.astype(np.uint8), "RGB"), report


def stitch_paths(paths, **kw):
    """Tiện ích: ghép từ danh sách đường dẫn PNG (đã sắp thứ tự)."""
    from PIL import Image
    return stitch_frames([Image.open(p).convert("RGB") for p in paths], **kw)


def _largest_band(motion, motion_eps, pad, size, min_span):
    """Dải chỉ số liên tục lớn nhất có motion > ngưỡng; pad co VÀO TRONG (nới ra
    sẽ ngoạm px vùng dính → lệch ghép tích lũy). Không rõ → (0, size)."""
    active = motion > motion_eps
    if not active.any():
        return 0, size
    idx = np.where(active)[0]
    splits = np.where(np.diff(idx) > 6)[0]
    band = max(np.split(idx, splits + 1), key=len)
    a = int(band[0]) + pad
    b = int(band[-1]) + 1 - pad
    if b - a < min_span:
        return 0, size
    return a, b


def detect_scroll_rect(frames, motion_eps=3.0, pad=2):
    """Tìm HÌNH CHỮ NHẬT thực sự cuộn giữa các khung — loại cả thanh DÍNH ngang
    (header/footer/ô nhập) LẪN cột tĩnh dọc (sidebar/thanh cuộn), ví dụ cửa sổ
    Claude: chỉ giữ đúng khung chat.

    Ý tưởng: vùng cuộn ⇒ pixel đổi giữa 2 khung liên tiếp; gộp abs-diff theo
    HÀNG → dải (y0,y1), theo CỘT → dải (x0,x1). Trả (x0, y0, x1, y1) theo pixel
    khung. Không rõ → cả khung.
    """
    arrs = [np.ascontiguousarray(np.asarray(f)[..., :3]) for f in frames]
    if not arrs:
        return 0, 0, 0, 0
    H, W = arrs[0].shape[:2]
    if len(arrs) < 2:
        return 0, 0, W, H
    grays = [a.mean(axis=2) for a in arrs]              # (H, W) mỗi khung
    row_m = np.zeros(H, np.float32)
    col_m = np.zeros(W, np.float32)
    for i in range(len(grays) - 1):
        d = np.abs(grays[i + 1] - grays[i])             # (H, W)
        row_m = np.maximum(row_m, d.mean(axis=1))
        col_m = np.maximum(col_m, d.mean(axis=0))
    y0, y1 = _largest_band(row_m, motion_eps, pad, H, min_span=16)
    x0, x1 = _largest_band(col_m, motion_eps, pad, W, min_span=32)
    return x0, y0, x1, y1


def detect_scroll_band(frames, motion_eps=3.0, pad=2):
    """(giữ cho tương thích) — chỉ dải HÀNG (y0, y1)."""
    x0, y0, x1, y1 = detect_scroll_rect(frames, motion_eps, pad)
    return y0, y1


def stitch_scroll(frames, axes="both", **kw):
    """Ghép cho Mode 8 (auto-scroll): dò vùng cuộn → crop phần dính → ghép.

    axes="both" (chọn CỬA SỔ): cắt cả hàng lẫn cột (loại header + sidebar).
    axes="rows" (chọn VÙNG tay): chỉ cắt hàng dính trên/dưới — TÔN TRỌNG bề
    rộng người dùng đã chủ động khoanh (lề trống của bong bóng chat ít chuyển
    động, cắt cột sẽ ăn mất lề trái/phải họ muốn giữ).

    Trả (PIL.Image, report, (x0, y0, x1, y1))."""
    from PIL import Image
    arrs = [np.ascontiguousarray(np.asarray(f.convert("RGB")
            if hasattr(f, "convert") else f)[..., :3]) for f in frames]
    x0, y0, x1, y1 = detect_scroll_rect(arrs)
    if axes == "rows":
        x0, x1 = 0, arrs[0].shape[1]
    cropped = [Image.fromarray(a[y0:y1, x0:x1]) for a in arrs]
    out, report = stitch_frames(cropped, **kw)
    return out, report, (x0, y0, x1, y1)
