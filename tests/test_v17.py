import base64, tempfile, unittest
from pathlib import Path
from hv5.web import handle_upload

class TestV17WebUpload(unittest.TestCase):
    def test_upload_handler(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = base64.b64decode("cCBlZGdlIDQgNAplIDEgMgplIDIgMwplIDMgNAplIDIgMQo=")
            res = handle_upload({"filename": "square.col", "data_b64": "cCBlZGdlIDQgNAplIDEgMgplIDIgMwplIDMgNAplIDIgMQo="}, Path(tmp))
            self.assertEqual(res["path"], "data/uploads/square.col")
            self.assertTrue((Path(tmp) / "data" / "uploads" / "square.col").exists())

if __name__ == "__main__":
    unittest.main()
