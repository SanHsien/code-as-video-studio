import json
import tempfile
import unittest
from pathlib import Path
from tools.compare_renders import compare

try:
    from PIL import Image
except ImportError:
    Image = None


@unittest.skipUnless(Image, "requires Pillow")
class Renders(unittest.TestCase):
    def test_pixels_and_schedule(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d)/"a", Path(d)/"b"
            row = dict(frame_index=0, timestamp_ms=0)
            data = dict(frames=[row], errors=[])
            image = Image.new("RGBA", (5, 4), "white")
            for folder in (a, b):
                folder.mkdir()
                (folder/"report.json").write_text(json.dumps(data))
                image.save(folder/"frame_0000.png")
            self.assertFalse(compare(a,b)["failed"])
            for color in [(255,0,0,255), (255,255,255,0)]:
                image.putpixel((2,1), color)
                image.save(b/"frame_0000.png")
                self.assertEqual(compare(a,b)["worst"][0]["box"], (2,1,3,2))
            row["timestamp_ms"] = 1
            (b/"report.json").write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                compare(a,b)
