import shutil
import unittest
from pathlib import Path
from scan import hints, recognize, render

class ReceiptScan(unittest.TestCase):
    def test_ambiguous_and_missing_stay_unfilled(self):
        result=hints("INR 5,000.00\nAmount: 6,000.00\nNo reference shown")
        self.assertEqual(result["Amount"],"Ambiguous")
        self.assertEqual(result["Reference"],"Not read")
        content=render("example","<b>INR 5,000.00</b>\nINR 6,000.00")
        self.assertIn("&lt;b&gt;",content)
        self.assertIn('name="amount" value=""',content)

    def test_rejects_unsupported_file_and_excess_pixels(self):
        for data in (b"PDF", b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"+b"\xff"*8):
            with self.assertRaises(ValueError): recognize(data)

    @unittest.skipUnless(shutil.which("tesseract"),"Optional local OCR engine not installed")
    def test_ocr_synthetic_receipt(self):
        data=(Path(__file__).parent/"fixtures/fictional-receipt.png").read_bytes()
        result=hints(recognize(data))
        self.assertEqual(result,{"Amount":"5000.00","Reference":"DEMO12345","Printed date and time":"2026-12-12 11:00"})
        self.assertNotIn("Receiving account",result)
