import tempfile
import unittest
from pathlib import Path
from app.services.uploads import valid_admin_key, save_upload, source_name

class FakeUpload:
    def __init__(self, chunks): self.chunks = iter(chunks)
    async def read(self, size): return next(self.chunks,b"")

class UploadTests(unittest.IsolatedAsyncioTestCase):
    def test_admin_key(self):
        self.assertFalse(valid_admin_key("change-me","change-me"))
        self.assertFalse(valid_admin_key("",""))
        self.assertFalse(valid_admin_key("secret","wrong"))
        self.assertTrue(valid_admin_key("secret","secret"))
    def test_source_name_validation(self):
        self.assertEqual(source_name(r"C:\Users\test\policy.pdf"),"policy.pdf")
        self.assertEqual(source_name("../folder/नियम.pdf"),"नियम.pdf")
        for name in (None,"","..","folder/","bad\nname.pdf","bad\u202ename.pdf","a"*241):
            with self.subTest(name=name),self.assertRaises(ValueError):
                source_name(name)

    async def test_unique_files(self):
        with tempfile.TemporaryDirectory() as d:
            a = await save_upload(FakeUpload([b"a"]),d,".txt")
            b = await save_upload(FakeUpload([b"b"]),d,".txt")
            self.assertNotEqual(a,b)
            self.assertEqual(a.read_bytes(),b"a")
            self.assertEqual(b.read_bytes(),b"b")
    async def test_over_limit_cleans_up(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"size limit"):
                await save_upload(FakeUpload([b"ab",b"cd"]),d,".txt",limit=3)
            self.assertEqual(list(Path(d).iterdir()),[])
    async def test_empty_cleans_up(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"empty"):
                await save_upload(FakeUpload([]),d,".txt")
            self.assertEqual(list(Path(d).iterdir()),[])
