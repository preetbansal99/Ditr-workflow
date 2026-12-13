"""Local, transient OCR for fictional receipt images. No automatic verification."""
import re
import shutil
import subprocess
from html import escape
from struct import unpack
from ledger import ACCOUNTS

MAX_IMAGE = 2_000_000

def recognize(image):
    if not 0 < len(image) <= MAX_IMAGE or not (
        image.startswith(b"\x89PNG\r\n\x1a\n") or image.startswith(b"\xff\xd8\xff")
    ):
        raise ValueError("Choose a PNG or JPEG under 2 MB.")
    if image.startswith(b"\x89PNG"):
        if len(image)<24 or image[12:16]!=b"IHDR":
            raise ValueError("Invalid PNG image.")
        width, height = unpack(">II",image[16:24])
    else:
        width, height = jpeg_size(image)
    if not (1 <= width <= 5000 and 1 <= height <= 5000 and width * height <= 10_000_000):
        raise ValueError("Image exceeds the local pixel limit.")
    binary = shutil.which("tesseract")
    if not binary:
        raise ValueError("Local OCR isn’t installed here. Use Apple Live Text or enter the receipt manually.")
    try:
        p = subprocess.run([binary,"stdin","stdout","-l","eng","--psm","6"],input=image,
                           capture_output=True,timeout=8,check=False)
    except (subprocess.TimeoutExpired, OSError) as err:
        raise ValueError("Could not read the image locally.") from err
    if p.returncode or not p.stdout.strip():
        raise ValueError("No readable receipt text found. Try a clearer image or enter it manually.")
    return p.stdout[:12000].decode("utf-8","replace")

def jpeg_size(data):
    i = 2
    sof = {0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf}
    while i+4 <= len(data) and data[i] == 255:
        i += 1
        while i < len(data) and data[i] == 255:
            i += 1
        if i+3 > len(data): break
        marker = data[i]
        if marker in (0xda,0xd9): break
        size = int.from_bytes(data[i+1:i+3],"big")
        if size<2 or i+1+size>len(data): break
        if marker in sof and size>=7:
            height,width = unpack(">HH",data[i+4:i+8])
            return width,height
        i += 1+size
    raise ValueError("Invalid JPEG image.")

def hints(text):
    specs = {
        "Amount": r"(?:₹|INR\s*|(?:amount\s*[:=]\s*))([1-9][\d,]*(?:\.\d{1,2})?)(?![\d,.])",
        "Reference": r"(?:\bUTR\b|\bRRN\b|\bTransaction (?:ID|reference)\b)\s*[:#-]?\s*([A-Za-z0-9-]{5,40})",
        "Printed date and time": r"\b(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?)\b",
    }
    found = {}
    for label, pattern in specs.items():
        matches = list(dict.fromkeys(m.strip() for m in re.findall(pattern,text,re.I)))
        found[label] = matches[0] if len(matches)==1 else ("Ambiguous" if matches else "Not read")
    return found

def render(csrf, transcript=None, error=None):
    base = f'''<section><h1>Scan a sample receipt</h1><p>Use only fictional PNG or JPEG images in this demo. Text extraction runs on this computer. The app doesn’t save the image or the extracted text.</p><form method="post" action="/scan" enctype="multipart/form-data"><label>Receipt photo <input type="file" name="image" accept="image/png,image/jpeg" required></label><button type="submit">Read image locally</button></form></section>'''
    if error: return base+f'<p role="alert">{escape(error)}</p>'
    if transcript is None: return base
    matched = hints(transcript)
    fields = ''.join(f'<dt>{escape(label)}</dt><dd>{escape(v)}</dd>' for label,v in matched.items())
    pending = lambda label: matched[label] if matched[label] not in {"Ambiguous","Not read"} else ""
    amount = escape(pending("Amount").replace(",",""),quote=True)
    ref = escape(pending("Reference"),quote=True)
    date = escape(pending("Printed date and time").replace(" ","T")[:16],quote=True)
    accounts = "".join(f'<option value="{escape(alias,quote=True)}">{escape(alias)}</option>' for alias in ACCOUNTS)
    stage = f'''<form method="post" action="/ledger"><input type="hidden" name="action" value="receipt">
        <label>Enrollment ID <input name="enrollment_id" inputmode="numeric" required></label>
        <label>Amount (₹) <input name="amount" value="{amount}" inputmode="decimal" required></label>
        <label>Reference <input name="reference" value="{ref}" required></label>
        <label>Printed time (IST) <input type="datetime-local" name="paid_at" value="{date}" required></label>
        <label>Receiving account alias <select name="account" required><option value="">Choose after checking the bank</option>{accounts}</select></label>
        <button type="submit">Stage pending receipt</button></form>'''
    return base+f'''<section><h2>Unverified suggestions</h2><dl>{fields}<dt>Receiving account</dt><dd>Check against the receiving bank. Never infer from the sender’s debited account.</dd></dl><details><summary>Read extracted text</summary><pre>{escape(transcript)}</pre></details><p>Review the extracted fields before saving. This never marks money as received.</p>{stage}</section>'''
