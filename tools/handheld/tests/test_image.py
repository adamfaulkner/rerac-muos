"""Synthetic GPT validation; no actual firmware image is read by these tests."""

from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from image import partitions


def synthetic_image(ranges=((8, 23),)):
    image = bytearray(32 * 512)
    table = bytearray(512)
    for number, (first, last) in enumerate(ranges):
        entry = number * 128
        table[entry:entry + 16] = b"\x01" * 16
        struct.pack_into("<QQ", table, entry + 32, first, last)
        table[entry + 56:entry + 68] = "rootfs".encode("utf-16-le")
    header = bytearray(512)
    header[:8] = b"EFI PART"
    struct.pack_into("<II", header, 8, 0x10000, 92)
    struct.pack_into("<QQQQ", header, 24, 1, 31, 3, 30)
    struct.pack_into("<QIII", header, 72, 2, 4, 128, zlib.crc32(table))
    struct.pack_into("<I", header, 16, zlib.crc32(header[:92]))
    image[512:1024] = header
    image[1024:1536] = table
    image[8 * 512 + 1080:8 * 512 + 1082] = b"\x53\xef"
    return image


class ImageChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "firmware.img"

    def test_ext_partition_offsets_and_names(self):
        self.path.write_bytes(synthetic_image())
        records = partitions(self.path)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["name"], "rootfs")
        self.assertEqual(records[0]["offset"], 4096)
        self.assertEqual(records[0]["bytes"], 8192)
        self.assertEqual(records[0]["filesystem"], "ext")

    def test_header_and_table_corruption_are_rejected(self):
        for offset in [600, 1100]:
            image = synthetic_image()
            image[offset] ^= 1
            self.path.write_bytes(image)
            with self.assertRaises(ValueError):
                partitions(self.path)

    def test_out_of_bounds_and_overlapping_ranges_are_rejected(self):
        for ranges in [((8, 40),), ((8, 23), (20, 25))]:
            self.path.write_bytes(synthetic_image(ranges))
            with self.assertRaises(ValueError):
                partitions(self.path)

    def test_truncated_header_is_a_controlled_failure(self):
        self.path.write_bytes(b"\0" * 512 + b"EFI PART")
        with self.assertRaises(ValueError):
            partitions(self.path)
