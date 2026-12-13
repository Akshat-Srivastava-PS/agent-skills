#!/usr/bin/env python3
"""Compare two screenshots pixel by pixel. Pure-Python PNG decoder
(zlib + unfiltering; color types 0/2/3/4/6, bit depth 8 or 16, non-interlaced)
plus PPM (P6/P3) fallback. Two tolerances, like Playwright/pixelmatch:
--pixel-threshold (per-pixel channel delta 0-255 that counts as different)
and --max-diff-ratio (share of pixels allowed to differ). Reports % changed,
mean/max delta, and the bounding box + quadrant summary of changed pixels.
Intentional changes still need a human eyeball — this measures, it does not
approve. Exit 1 if over tolerance. Stdlib only.
"""
import argparse, json, struct, sys, zlib


def read_png(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, plte, trns = 8, b"", None, None
    width = height = bit_depth = color_type = interlace = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"PLTE":
            plte = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
        pos += 12 + length
    if interlace:
        raise ValueError("interlaced (Adam7) PNG not supported — re-export non-interlaced or use PPM")
    if bit_depth not in (8, 16):
        raise ValueError(f"bit depth {bit_depth} not supported (8/16 only)")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    raw = zlib.decompress(idat)
    step = 2 if bit_depth == 16 else 1
    bpp = channels * step
    stride = width * bpp
    out = bytearray(height * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        ftype = raw[p]; p += 1
        line = bytearray(raw[p:p + stride]); p += stride
        if ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
        elif ftype != 0:
            raise ValueError(f"unknown PNG filter {ftype}")
        out[y * stride:(y + 1) * stride] = line
        prev = line
    # normalize to RGB tuples
    pixels = []
    for i in range(width * height):
        base = i * bpp
        vals = [out[base + j * step] for j in range(channels)]  # high byte for 16-bit
        if color_type == 0:
            pixels.append((vals[0], vals[0], vals[0]))
        elif color_type == 3:
            pixels.append(plte[vals[0]] if plte and vals[0] < len(plte) else (0, 0, 0))
        elif color_type == 4:
            pixels.append((vals[0], vals[0], vals[0]))
        else:
            pixels.append((vals[0], vals[1], vals[2]))
    return width, height, pixels


def read_ppm(data):
    tokens, i = [], 0
    while len(tokens) < 4:
        while i < len(data) and chr(data[i]) in " \t\r\n":
            i += 1
        if data[i:i + 1] == b"#":
            while i < len(data) and data[i] != 0x0A:
                i += 1
            continue
        j = i
        while j < len(data) and chr(data[j]) not in " \t\r\n":
            j += 1
        tokens.append(data[i:j].decode()); i = j
    magic, width, height, maxval = tokens[0], int(tokens[1]), int(tokens[2]), int(tokens[3])
    if magic not in ("P6", "P3"):
        raise ValueError("not a PPM (P6/P3)")
    if magic == "P6":
        body = data[i + 1:i + 1 + width * height * 3]
        pixels = [(body[k], body[k + 1], body[k + 2]) for k in range(0, len(body), 3)]
    else:
        nums = [int(x) for x in data[i:].split()]
        pixels = [(nums[k], nums[k + 1], nums[k + 2]) for k in range(0, len(nums) - 2, 3)]
    if maxval != 255:
        pixels = [tuple(round(c * 255 / maxval) for c in px) for px in pixels]
    return width, height, pixels


def read_image(path):
    data = open(path, "rb").read()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return read_png(data)
    if data[:2] in (b"P6", b"P3"):
        return read_ppm(data)
    raise ValueError(f"unsupported image format: {path} (PNG or PPM)")


def compare(a, b, pixel_threshold=24, max_diff_ratio=0.001):
    wa, ha, pa = a
    wb, hb, pb = b
    if (wa, ha) != (wb, hb):
        return {"gate": "visual", "verdict": "fail",
                "error": f"dimension mismatch {wa}x{ha} vs {wb}x{hb} — layout changed or wrong viewport"}
    changed = 0
    total_delta = 0
    max_delta = 0
    minx, miny, maxx, maxy = wa, ha, -1, -1
    quadrants = {"top-left": 0, "top-right": 0, "bottom-left": 0, "bottom-right": 0}
    for idx, (px, py) in enumerate(zip(pa, pb)):
        d = max(abs(px[c] - py[c]) for c in range(3))
        total_delta += d
        if d > max_delta:
            max_delta = d
        if d > pixel_threshold:
            changed += 1
            x, y = idx % wa, idx // wa
            minx, miny = min(minx, x), min(miny, y)
            maxx, maxy = max(maxx, x), max(maxy, y)
            q = ("top" if y < ha / 2 else "bottom") + "-" + ("left" if x < wa / 2 else "right")
            quadrants[q] += 1
    n = wa * ha
    ratio = changed / n if n else 0
    return {"gate": "visual", "width": wa, "height": ha, "pixels": n,
            "changed_pixels": changed, "changed_ratio": round(ratio, 6),
            "changed_pct": round(100 * ratio, 4),
            "mean_channel_delta": round(total_delta / n, 3) if n else 0,
            "max_channel_delta": max_delta,
            "pixel_threshold": pixel_threshold, "max_diff_ratio": max_diff_ratio,
            "changed_bbox": None if changed == 0 else
                {"x0": minx, "y0": miny, "x1": maxx, "y1": maxy},
            "quadrants": quadrants,
            "verdict": "pass" if ratio <= max_diff_ratio else "fail",
            "note": "measures difference, not correctness — intentional changes need human review"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline")
    p.add_argument("candidate")
    p.add_argument("--pixel-threshold", type=int, default=24,
                   help="per-pixel max channel delta that counts as changed (0-255)")
    p.add_argument("--max-diff-ratio", type=float, default=0.001,
                   help="share of pixels allowed to change (0.001 = 0.1%%)")
    p.add_argument("--json-out")
    args = p.parse_args(argv)
    try:
        report = compare(read_image(args.baseline), read_image(args.candidate),
                         args.pixel_threshold, args.max_diff_ratio)
    except (OSError, ValueError, zlib.error, struct.error, IndexError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    report["baseline"], report["candidate"] = args.baseline, args.candidate
    out = json.dumps(report, indent=2)
    if args.json_out:
        open(args.json_out, "w").write(out + "\n")
    print(out)
    return 1 if report["verdict"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
