"""Collects what a customer gets in release/, and refuses to finish if staff data is found in it.

Run after build.bat, with the same Python that built the program:  python tools/make_release.py
"""
import hashlib
import importlib.metadata as metadata
import json
import re
import shutil
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pypdfium2 as pdfium
from PyInstaller.archive.readers import CArchiveReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import quota_core as core

VERSION = "1.8.0"
EXE = "PaperCut Quota Updater.exe"
TARGET = ROOT / "release" / f"PaperCut-Quota-Updater-{VERSION}"
PACKAGES = ("openpyxl", "et_xmlfile", "defusedxml", "pypdfium2", "pyinstaller")
# These words must never reach a customer. The usernames in user_list.pdf are added.
PRIVATE = [re.escape(str(Path.home())), re.escape(Path.home().name + "\\AppData"), r"172\.(1[6-9]|2\d|3[01])\.\d+\.\d+",
           r"192\.168\.\d+\.\d+", r"[\w.]+@(?!example\.)[\w-]+\.(com|net|org)\.?bd?"]


def licences():
    parts = ["Third-party software in PaperCut Quota Updater\n"]
    for name in PACKAGES:
        for file in metadata.files(name):
            path = str(file).replace("\\", "/")
            if re.search(r"licen[cs]e|copying", path, re.I) and not re.search(r"android|musl|emscripten", path) \
                    and file.locate().is_file():
                parts.append(f"{'=' * 78}\n{name} {metadata.version(name)}: {file.name}\n{'=' * 78}\n"
                             + file.locate().read_text(encoding="utf-8", errors="replace"))
    for title, file in (("Python for Windows, and the libraries it contains", "python-for-windows.txt"), ("Expat", "expat.txt"),
                        ("Other native libraries", "native-libraries.txt")):
        parts.append(f"{'=' * 78}\n{title}\n{'=' * 78}\n"
                     + (ROOT / "tools" / "licences" / file).read_text(encoding="utf-8", errors="replace"))
    tcl = next(iter(Path(sys.base_prefix).glob("tcl/**/license.terms")), None)
    if tcl:
        parts.append(f"{'=' * 78}\nTcl/Tk\n{'=' * 78}\n" + tcl.read_text(encoding="utf-8", errors="replace"))
    text = "\n\n".join(parts)
    missing = [name for name in ("PDFium", "Tcl", "OpenSSL", "openpyxl", "defusedxml", "Expat", "PyInstaller", "libffi", "bzip2", "zlib",
                                 "Zstandard", "mpdecimal", "Apache-2.0.txt")
               if name.lower() not in text.lower()]
    if missing:
        sys.exit(f"No licence text for: {', '.join(missing)}")
    return text


def parts_list():
    import pyexpat
    import ssl
    import tkinter
    items = [("python", sys.version.split()[0], None), ("tcl-tk", str(tkinter.Tcl().call("info", "patchlevel")), None),
             ("openssl", ssl.OPENSSL_VERSION.split()[1], None), ("expat", pyexpat.EXPAT_VERSION.removeprefix("expat_"), None),
             ("pdfium", str(pdfium.PDFIUM_INFO).split("@")[0], None)]
    items += [(name, metadata.version(name), f"pkg:pypi/{name.replace('_', '-')}@{metadata.version(name)}") for name in PACKAGES]
    return {
        "bomFormat": "CycloneDX", "specVersion": "1.5", "serialNumber": f"urn:uuid:{uuid.uuid4()}", "version": 1,
        "metadata": {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "component": {"type": "application", "name": "PaperCut Quota Updater", "version": VERSION}},
        "components": [{"type": "library", "name": name, "version": version, **({"purl": purl} if purl else {})}
                       for name, version, purl in items]}


def readable(path):
    """All text in a file, including the unpacked program."""
    if path.suffix == ".pdf":
        with pdfium.PdfDocument(path) as doc:
            return "\n".join(page.get_textpage().get_text_range() for page in doc)
    data = [path.read_bytes()]
    if path.suffix == ".exe":
        archive = CArchiveReader(str(path))
        data += [archive.extract(name) or b"" for name in archive.toc if not name.lower().endswith((".dll", ".pyd", ".pyz"))]
        code = archive.open_embedded_archive(next(name for name in archive.toc if name.lower().startswith("pyz")))
        data += [code.extract(name, raw=True) or b"" for name in code.toc]
    return "\n".join(part.decode("latin-1") for part in data)


def main():
    package = TARGET.with_suffix(TARGET.suffix + ".zip")
    package.unlink(missing_ok=True)  # an old package must not be mistaken for a new one if something fails below
    if TARGET.exists():
        shutil.rmtree(TARGET)
    notices = licences()
    TARGET.mkdir(parents=True)
    shutil.copy2(ROOT / EXE, TARGET)
    for name in ("User-Guide-English.pdf", "User-Guide-Bangla.pdf", "Security-Whitepaper.pdf"):
        shutil.copy2(ROOT / "docs" / name, TARGET)
    (TARGET / "THIRD-PARTY-LICENSES.txt").write_text(notices, encoding="utf-8")
    (TARGET / "sbom.cdx.json").write_text(json.dumps(parts_list(), indent=1), encoding="utf-8")

    names = set()
    if (ROOT / "user_list.pdf").exists():
        names = {name for name in core.read_user_list(ROOT / "user_list.pdf").users if len(name) > 7 and "." in name}
    private = re.compile("|".join(PRIVATE[:4]), re.I)
    problems = []
    for path in sorted(TARGET.iterdir()):
        text = readable(path)
        # Licence texts and libraries name their authors; only our own files are searched for e-mail addresses.
        # Python's own "ipaddress" module names the private address ranges.
        found = {match.group() for match in private.finditer(text)} - {"192.168.0.0", "172.16.0.0"}
        found |= names & {word.strip(".") for word in re.findall(r"[a-z0-9_.]{8,60}", text.lower())}
        if path.suffix == ".pdf":
            found |= {match.group() for match in re.finditer(PRIVATE[4], text)}
        problems += [f"{path.name}: {item}" for item in found]
    if problems:
        shutil.rmtree(TARGET)
        sys.exit("Private data found, so the release was removed:\n" + "\n".join(problems[:20]))

    sums = "".join(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in sorted(TARGET.iterdir()))
    (TARGET / "SHA256SUMS.txt").write_text(sums, encoding="utf-8")
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(TARGET.iterdir()):
            archive.write(path, f"{TARGET.name}/{path.name}")
    print(f"checked {len(names)} usernames; {package.name} {package.stat().st_size // 1024:,} KB")
    print(sums)


if __name__ == "__main__":
    main()
