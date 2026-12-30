"""The footer photo: any picture becomes a small square copy, centred and the right way up."""

import struct
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "mods" / "factory-sidebar" / "avatar.ps1"
RED, GREEN, BLUE = (255, 0, 0), (0, 255, 0), (0, 0, 255)


def write_png(path, width, height, colour_at):
    rows = b"".join(b"\0" + b"".join(bytes(colour_at(x, y)) for x in range(width)) for y in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def read_png(path):
    """(width, height, pixel(x, y) -> (r, g, b)) of an 8-bit RGB or RGBA PNG."""
    data, at, idat = path.read_bytes(), 8, b""
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        if kind == b"IHDR":
            width, height, depth, colour = struct.unpack(">IIBB", body[:10])
        if kind == b"IDAT":
            idat += body
        at += size + 12
    assert depth == 8 and colour in (2, 6), (depth, colour)
    step = 4 if colour == 6 else 3
    raw, stride, lines, above = zlib.decompress(idat), width * step, [], bytearray(width * step)
    for y in range(height):
        kind, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a, b, c = line[i - step] if i >= step else 0, above[i], above[i - step] if i >= step else 0
            p = a + b - c
            paeth = min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]
            line[i] = (line[i] + (0, a, b, (a + b) // 2, paeth)[kind]) & 255
        lines.append(line)
        above = line
    return width, height, lambda x, y: tuple(lines[y][x * step:x * step + 3])


def near(colour, expected):
    return all(abs(a - b) < 40 for a, b in zip(colour, expected))


class Avatar(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # Spaces, an apostrophe, brackets and non-ASCII: all legal in Windows file names.
        self.pictures = Path(folder.name) / "Nina's [pics] नमस्ते"
        self.pictures.mkdir()
        self.saved = Path(folder.name) / "data" / "factory-sidebar"

    def run_script(self, source):
        return subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT),
             "-Source", str(source), "-Folder", str(self.saved)],
            capture_output=True, text=True, timeout=60)

    def convert(self, source):
        done = self.run_script(source)
        self.assertEqual(done.returncode, 0, done.stderr)
        return read_png(self.saved / done.stdout.strip())

    def test_a_wide_picture_keeps_its_middle(self):
        source = self.pictures / "wide.png"
        write_png(source, 300, 100, lambda x, y: RED if x < 100 else GREEN if x < 200 else BLUE)
        width, height, pixel = self.convert(source)
        self.assertEqual((width, height), (88, 88))
        for x in (3, 44, 84):
            self.assertTrue(near(pixel(x, 44), GREEN), (x, pixel(x, 44)))

    def test_a_tall_picture_keeps_its_middle(self):
        source = self.pictures / "tall.png"
        write_png(source, 100, 300, lambda x, y: RED if y < 100 else GREEN if y < 200 else BLUE)
        _, _, pixel = self.convert(source)
        for y in (3, 44, 84):
            self.assertTrue(near(pixel(44, y), GREEN), (y, pixel(44, y)))

    def test_a_phone_photo_stored_sideways_is_turned_upright(self):
        # Stored with red on the left; "rotate 90 degrees to view" (EXIF 6) puts red on top.
        source = self.pictures / "sideways.jpg"
        flat = self.pictures / "flat.png"
        write_png(flat, 200, 200, lambda x, y: RED if x < 100 else BLUE)
        make = (
            "$ErrorActionPreference='Stop'; [void][Reflection.Assembly]::LoadWithPartialName('PresentationCore');"
            "$in=[IO.File]::OpenRead($env:FLAT);"
            "$frame=[Windows.Media.Imaging.BitmapDecoder]::Create($in,'None','OnLoad').Frames[0];"
            "$meta=New-Object Windows.Media.Imaging.BitmapMetadata 'jpg';"
            "$meta.SetQuery('/app1/ifd/{ushort=274}',[uint16]6);"
            "$jpg=New-Object Windows.Media.Imaging.JpegBitmapEncoder;"
            "$jpg.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($frame,$null,$meta,$null));"
            "$out=[IO.File]::Create($env:SIDEWAYS); $jpg.Save($out); $out.Close(); $in.Close()")
        import os
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", make], check=True, timeout=60,
                       env={**os.environ, "FLAT": str(flat), "SIDEWAYS": str(source)})
        _, _, pixel = self.convert(source)
        self.assertTrue(near(pixel(44, 10), RED), pixel(44, 10))
        self.assertTrue(near(pixel(44, 77), BLUE), pixel(44, 77))

    def test_a_new_picture_gets_a_new_name_and_replaces_the_old_copy(self):
        source = self.pictures / "one.png"
        write_png(source, 90, 90, lambda x, y: GREEN)
        first = self.run_script(source).stdout.strip()
        second = self.run_script(source).stdout.strip()
        self.assertNotEqual(first, second)
        self.assertEqual([p.name for p in self.saved.iterdir()], [second])

    def test_a_file_that_is_no_picture_fails_and_keeps_the_old_copy(self):
        source = self.pictures / "good.png"
        write_png(source, 90, 90, lambda x, y: GREEN)
        kept = self.run_script(source).stdout.strip()
        broken = self.pictures / "broken.jpg"
        broken.write_text("not a picture")
        done = self.run_script(broken)
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(done.stdout.strip(), "")
        self.assertEqual([p.name for p in self.saved.iterdir()], [kept])


if __name__ == "__main__":
    unittest.main()
