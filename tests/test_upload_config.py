import tempfile
import unittest
from pathlib import Path
from app.services.uploads import save_upload, valid_admin_key

class Upload:
    async def read(self,size): return "not bytes"

class UploadConfigTests(unittest.IsolatedAsyncioTestCase):
    async def test_reject_invalid_config_without_files(self):
        with tempfile.TemporaryDirectory() as d:
            for suffix,limit in (("../x",10),(".txt",0),(".txt",True),(".txt",10)):
                with self.assertRaises(ValueError):
                    await save_upload(Upload(),d,suffix,limit)
                self.assertEqual(list(Path(d).iterdir()),[])
    def test_invalid_key_types(self):
        self.assertFalse(valid_admin_key("secret",123))
        self.assertFalse(valid_admin_key([], "secret"))
