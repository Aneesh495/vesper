"""Independent EXR verifier accepts only the documented scanline layout."""
import struct
import tempfile
import unittest
from pathlib import Path

from exr_read import read


def image(overrides=None):
    attrs = {
        "compression": ("compression", b"\0"),
        "dataWindow": ("box2i", struct.pack("<4i", 0, 0, 0, 0)),
        "channels": ("chlist", b"R\0" + struct.pack("<4I", 2, 0, 1, 1) + b"\0"),
        "vesper": ("string", b"fixture"),
    }
    attrs.update(overrides or {})
    header = struct.pack("<II", 20000630, 2)
    for name, attr in attrs.items():
        if attr is None:
            continue
        kind, value = attr
        header += name.encode() + b"\0" + kind.encode() + b"\0" + struct.pack("<I", len(value)) + value
    header += b"\0"
    return header + struct.pack("<Q", len(header) + 8) + struct.pack("<IIf", 0, 4, .5)


class ExrReaderTests(unittest.TestCase):
    def test_attribute_types_and_presence_are_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.exr"
            for overrides in (
                {"compression": ("int", b"\0")},
                {"dataWindow": ("string", struct.pack("<4i", 0, 0, 0, 0))},
                {"channels": ("string", b"R\0" + struct.pack("<4I", 2, 0, 1, 1) + b"\0")},
                {"vesper": ("int", b"fixture")},
                {"compression": None},
            ):
                with self.subTest(overrides=overrides):
                    path.write_bytes(image(overrides))
                    with self.assertRaisesRegex(ValueError, "EXR attribute"):
                        read(path, ["R"])
            path.write_bytes(image())
            self.assertEqual(read(path, ["R"]), ((1, 1), {"R": [.5]}, "fixture"))


if __name__ == "__main__":
    unittest.main()
