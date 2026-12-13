import gzip
import struct
import unittest
import zlib

from lesslag.nbt import NBTError, dumps_nbt, loads_nbt


class TestNBT(unittest.TestCase):
    def test_roundtrip_compound(self):
        root = {"name": "hello", "count": 42, "pos": [1.5, 64.0, -3.5],
                "nested": {"a": 1, "b": "x"}, "flag": 1}
        back = loads_nbt(dumps_nbt(root))
        self.assertEqual(back["name"], "hello")
        self.assertEqual(back["count"], 42)
        self.assertEqual(back["nested"]["b"], "x")
        self.assertEqual(len(back["pos"]), 3)

    def test_gzip_and_zlib_payloads(self):
        raw = dumps_nbt({"x": 7})
        self.assertEqual(loads_nbt(gzip.compress(raw))["x"], 7)
        self.assertEqual(loads_nbt(zlib.compress(raw))["x"], 7)

    def test_arrays(self):
        root = {"bytes": b"\x01\x02\x03", "ints": [1, -2, 3]}
        # writer infers ints as list-of-int tag; reader returns list
        back = loads_nbt(dumps_nbt(root))
        self.assertEqual(back["bytes"], b"\x01\x02\x03")
        self.assertEqual(back["ints"], [1, -2, 3])

    def test_corrupt_inputs_raise_nbt_error_not_crash(self):
        for bad in (b"", b"\x00", b"\x0a\x00\x00", b"\xff" * 100,
                    b"\x0a\x00\x00\x63\x00\x01x", gzip.compress(b"not nbt")):
            with self.assertRaises(NBTError):
                loads_nbt(bad)

    def test_truncated_raises(self):
        raw = dumps_nbt({"a": "x" * 100})
        with self.assertRaises(NBTError):
            loads_nbt(raw[:10])

    def test_deep_nesting_limited(self):
        # Hand-build deeply nested compounds: tag 10 repeated.
        payload = bytearray(b"\x0a\x00\x00")
        for _ in range(300):
            payload += b"\x0a\x00\x01a"
        payload += b"\x00" * 301
        with self.assertRaises(NBTError):
            loads_nbt(bytes(payload))


if __name__ == "__main__":
    unittest.main()
