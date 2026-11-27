from __future__ import annotations

import io
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.cv_parser import CVParseError, extract_text_from_bytes


class TestCvParser(unittest.TestCase):
    def test_extract_docx_via_ooxml(self) -> None:
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body>"
            "<w:p><w:r><w:t>Divina Luyeye - Programme Grande École</w:t></w:r></w:p>"
            "<w:p><w:r><w:t>Gestion administrative et TVA</w:t></w:r></w:p>"
            "</w:body></w:document>"
        )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("word/document.xml", xml)

        extracted = extract_text_from_bytes("cv_divina.docx", buf.getvalue())
        self.assertIn("Divina Luyeye", extracted)
        self.assertIn("TVA", extracted)

    def test_unsupported_extension_raises(self) -> None:
        with self.assertRaises(CVParseError):
            extract_text_from_bytes("cv.png", b"binary")


if __name__ == "__main__":
    unittest.main()
