"""
spike_capture_probe.py — so 2 cách chụp vùng LẶP trên macOS: mss vs Quartz
CGWindowListCreateImage. In diff-so-với-lần-trước mỗi 0.5s trong 15s. Cuộn PDF
trong lúc chạy: cách nào phản ánh cuộn (diff lớn) là cách chụp LIVE; cách nào
diff ~0 là bị stale.
"""
import sys, time
import numpy as np
from PIL import Image
import capture

REGION = (351, 151, 789, 989)   # vùng PDF (toạ độ global từ lần chọn trước)


def mss_grab(region):
    s = capture.capture_region(*region)
    if s is None or s.image is None:
        return None
    return np.asarray(s.image.convert("RGB"))


def quartz_grab(region):
    import Quartz
    x, y, w, h = region
    ci = Quartz.CGWindowListCreateImage(
        Quartz.CGRectMake(x, y, w, h),
        Quartz.kCGWindowListOptionOnScreenOnly,
        Quartz.kCGNullWindowID,
        Quartz.kCGWindowImageDefault)
    if ci is None:
        return None
    W = Quartz.CGImageGetWidth(ci)
    H = Quartz.CGImageGetHeight(ci)
    bpr = Quartz.CGImageGetBytesPerRow(ci)
    prov = Quartz.CGImageGetDataProvider(ci)
    data = Quartz.CGDataProviderCopyData(prov)
    pil = Image.frombuffer("RGBA", (W, H), bytes(data), "raw", "BGRA", bpr, 1)
    return np.asarray(pil.convert("RGB"))


def d(a, b):
    if a is None or b is None or a.shape != b.shape:
        return -1.0
    return float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())


def main():
    lm = lq = None
    print("probe: mss vs Quartz — CUỘN PDF ngay bây giờ (15s)…", flush=True)
    for i in range(30):
        m = mss_grab(REGION)
        q = quartz_grab(REGION)
        print("i=%2d  mss%s dMSS=%6.2f   quartz%s dQZ=%6.2f" % (
            i, "x".join(map(str, m.shape[:2])) if m is not None else "None",
            d(m, lm),
            "x".join(map(str, q.shape[:2])) if q is not None else "None",
            d(q, lq)), flush=True)
        lm, lq = m, q
        time.sleep(0.5)
    print("probe xong.", flush=True)


if __name__ == "__main__":
    main()
