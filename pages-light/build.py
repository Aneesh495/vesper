from pathlib import Path
import hashlib
import json
import struct
import subprocess
import zlib

OUT = Path("build-light")
OUT.mkdir(exist_ok=True)
WIDTH, HEIGHT, SEED = 128, 96, 1789
SCENES = ("afterglow", "meridian", "furnace")


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def png(rgb):
    stride = 3 * WIDTH
    rows = b"".join(b"\0" + rgb[i:i + stride] for i in range(0, len(rgb), stride))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def render(scene, spp):
    prefix = OUT / f"{scene}-{spp}"
    raw = subprocess.check_output([
        "build-pages/vesper", "render", f"scenes/{scene}.vs", "--backend", "cpu",
        "--width", str(WIDTH), "--height", str(HEIGHT), "--spp", str(spp),
        "--seed", str(SEED), "--prefix", str(prefix),
    ])
    ppm = prefix.with_suffix(".ppm").read_bytes()
    header = f"P6\n{WIDTH} {HEIGHT}\n255\n".encode()
    assert ppm.startswith(header)
    rgb = ppm[len(header):]
    assert len(rgb) == WIDTH * HEIGHT * 3 and len(set(rgb)) > 10
    encoded = png(rgb)
    prefix.with_suffix(".png").write_bytes(encoded)
    prefix.with_suffix(".ppm").unlink()
    prefix.with_suffix(".exr").unlink()
    return rgb, {"file": prefix.with_suffix(".png").name, "spp": spp,
                 "pngSha256": digest(encoded), "rgbSha256": digest(rgb),
                 "source": f"scenes/{scene}.vs", "seed": SEED}


def main():
    entries = []
    for scene in SCENES:
        a, low = render(scene, 4)
        b, high = render(scene, 32)
        delta = bytes(abs(x - y) for x, y in zip(a, b))
        assert len(set(delta)) > 1
        image = png(delta)
        diff_file = f"{scene}-difference.png"
        (OUT / diff_file).write_bytes(image)
        entries.append({"scene": scene, "width": WIDTH, "height": HEIGHT,
                        "low": low, "high": high, "difference": {"file": diff_file,
                        "pngSha256": digest(image), "rgbSha256": digest(delta),
                        "meanAbsoluteChannelDifference": sum(delta) / len(delta)}})
    (OUT / "gallery.json").write_text(json.dumps(entries, indent=2) + "\n")
    print("Verified 6 original CPU renders and 3 exact display-channel difference images.")


if __name__ == "__main__":
    main()
