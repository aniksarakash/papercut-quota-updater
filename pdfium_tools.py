"""Everything that uses PDFium: reading words from a PDF, and drawing smooth pictures for the window.

PDFium must not be called from two threads at once, and the user list is read in the background, so every
use holds LOCK.
"""
import ctypes
import struct
import threading
import zlib

import pypdfium2 as pdfium
import pypdfium2.raw as raw

LOCK = threading.RLock()
MAX_PAGES, MAX_CHARACTERS = 5000, 50_000  # per file, per page


def read_words(data):
    """Return, for each page, a list of (x0, y0, x1, y1, word) in positions as displayed."""
    with LOCK:
        doc = pdfium.PdfDocument(data)
        count = len(doc)
    try:
        if count > MAX_PAGES:
            raise ValueError(f"more than {MAX_PAGES} pages")
        pages = []
        for index in range(count):
            with LOCK:  # released between pages, so that the window stays alive
                pages.append(_page_words(doc[index]))
        return pages
    finally:
        with LOCK:
            doc.close()


def _page_words(page):
    width, height = page.get_size()
    rotation, (left, bottom, _, _) = page.get_rotation(), page.get_mediabox()
    text = page.get_textpage()
    if text.count_chars() > MAX_CHARACTERS:
        raise ValueError("a page has too much text")
    box, words, word = raw.FS_RECTF(), [], None
    for index in range(text.count_chars()):
        character = chr(raw.FPDFText_GetUnicode(text, index))
        if character.isspace() or character == "\0":
            word = None
            continue
        raw.FPDFText_GetLooseCharBox(text, index, box)
        x0, y0, x1, y1 = box.left - left, box.bottom - bottom, box.right - left, box.top - bottom
        x0, y0, x1, y1 = {90: (y0, x0, y1, x1), 180: (width - x1, y0, width - x0, y1),
                          270: (width - y1, height - x1, width - y0, height - x0)}.get(
            rotation, (x0, height - y1, x1, height - y0))
        if not all(-1e6 < value < 1e6 for value in (x0, y0, x1, y1)):  # also catches "not a number"
            raise ValueError("a letter has no valid position")
        if word is None:
            word = [x0, y0, x1, y1, ""]
            words.append(word)
        word[:4] = min(word[0], x0), min(word[1], y0), max(word[2], x1), max(word[3], y1)
        word[4] += character
    return [tuple(word) for word in words]


def _rgb(colour):
    return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]


class Picture:
    """A small transparent drawing with smooth edges. Positions start at the top left; colours are "#RRGGBB"."""

    def __init__(self, width, height):
        self.width, self.height = width, height
        self.shapes = []

    def rect(self, x0, y0, x1, y1, fill, radius=0, line=None):
        self.shapes.append((self._rect, x0, y0, x1, y1, fill, min(radius, (x1 - x0) / 2, (y1 - y0) / 2), line))

    def circle(self, x, y, radius, fill):
        self.rect(x - radius, y - radius, x + radius, y + radius, fill, radius)

    def lines(self, points, colour, width):
        self.shapes.append((self._lines, points, colour, width))

    def letter(self, text, x, baseline, size, colour):
        """Bold text, centred on x."""
        self.shapes.append((self._letter, text, x, baseline, size, colour))

    def png(self, zoom=1.0, clip=None):
        """Return PNG data. `clip` is (x0, y0, x1, y1), before zooming."""
        width, height = max(1, round(self.width * zoom)), max(1, round(self.height * zoom))
        with LOCK:
            self.doc = raw.FPDF_CreateNewDocument()
            self.page = raw.FPDFPage_New(self.doc, 0, self.width, self.height)
            for paint, *values in self.shapes:
                paint(*values)
            raw.FPDFPage_GenerateContent(self.page)
            bitmap = raw.FPDFBitmap_Create(width, height, 1)
            raw.FPDFBitmap_FillRect(bitmap, 0, 0, width, height, 0)
            raw.FPDF_RenderPageBitmap(bitmap, self.page, 0, 0, width, height, 0, 0)
            stride = raw.FPDFBitmap_GetStride(bitmap)
            pixels = ctypes.string_at(raw.FPDFBitmap_GetBuffer(bitmap), stride * height)
            raw.FPDFBitmap_Destroy(bitmap)
            raw.FPDF_ClosePage(self.page)
            raw.FPDF_CloseDocument(self.doc)
        colours = bytearray(pixels)
        colours[0::4], colours[2::4] = pixels[2::4], pixels[0::4]  # PDFium has blue first, PNG red
        x0, y0, x1, y1 = (round(value * zoom) for value in clip) if clip else (0, 0, width, height)
        rows = b"".join(b"\0" + bytes(colours[y * stride + x0 * 4:y * stride + x1 * 4]) for y in range(y0, y1))

        def part(name, content):
            return struct.pack(">I", len(content)) + name + content + struct.pack(">I", zlib.crc32(name + content))
        return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", x1 - x0, y1 - y0, 8, 6, 0, 0, 0))
                + part(b"IDAT", zlib.compress(rows, 1)) + part(b"IEND", b""))

    # PDF positions start at the bottom left, so each y is turned around.

    def _rect(self, x0, y0, x1, y1, fill, r, line):
        top, bottom, k = self.height - y0, self.height - y1, r * .4477  # k makes a curve look like a quarter circle
        path = raw.FPDFPageObj_CreateNewPath(x0 + r, bottom)
        raw.FPDFPath_LineTo(path, x1 - r, bottom)
        if r:
            raw.FPDFPath_BezierTo(path, x1 - k, bottom, x1, bottom + k, x1, bottom + r)
        raw.FPDFPath_LineTo(path, x1, top - r)
        if r:
            raw.FPDFPath_BezierTo(path, x1, top - k, x1 - k, top, x1 - r, top)
        raw.FPDFPath_LineTo(path, x0 + r, top)
        if r:
            raw.FPDFPath_BezierTo(path, x0 + k, top, x0, top - k, x0, top - r)
        raw.FPDFPath_LineTo(path, x0, bottom + r)
        if r:
            raw.FPDFPath_BezierTo(path, x0, bottom + k, x0 + k, bottom, x0 + r, bottom)
        raw.FPDFPath_Close(path)
        raw.FPDFPageObj_SetFillColor(path, *_rgb(fill), 255)
        if line:
            raw.FPDFPageObj_SetStrokeColor(path, *_rgb(line), 255)
            raw.FPDFPageObj_SetStrokeWidth(path, 1)
        raw.FPDFPath_SetDrawMode(path, raw.FPDF_FILLMODE_WINDING, bool(line))
        raw.FPDFPage_InsertObject(self.page, path)

    def _lines(self, points, colour, width):
        path = raw.FPDFPageObj_CreateNewPath(points[0][0], self.height - points[0][1])
        for x, y in points[1:]:
            raw.FPDFPath_LineTo(path, x, self.height - y)
        raw.FPDFPageObj_SetStrokeColor(path, *_rgb(colour), 255)
        raw.FPDFPageObj_SetStrokeWidth(path, width)
        raw.FPDFPageObj_SetLineCap(path, raw.FPDF_LINECAP_ROUND)
        raw.FPDFPageObj_SetLineJoin(path, raw.FPDF_LINEJOIN_ROUND)
        raw.FPDFPath_SetDrawMode(path, raw.FPDF_FILLMODE_NONE, True)
        raw.FPDFPage_InsertObject(self.page, path)

    def _letter(self, text, x, baseline, size, colour):
        item = raw.FPDFPageObj_NewTextObj(self.doc, b"Helvetica-Bold", size)
        letters = (text + "\0").encode("utf-16-le")
        raw.FPDFText_SetText(item, ctypes.cast(ctypes.create_string_buffer(letters), raw.FPDF_WIDESTRING))
        raw.FPDFPageObj_SetFillColor(item, *_rgb(colour), 255)
        left, bottom, right, top = (ctypes.c_float() for _ in range(4))
        raw.FPDFPageObj_GetBounds(item, left, bottom, right, top)
        raw.FPDFPageObj_Transform(item, 1, 0, 0, 1, x - (left.value + right.value) / 2, self.height - baseline)
        raw.FPDFPage_InsertObject(self.page, item)
