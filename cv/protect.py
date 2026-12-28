"""Run ./cv/build.sh unlock on a new clone. Run ./cv/build.sh after edits."""
import argparse
import io
import secrets
import subprocess
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import pikepdf
from pyrage import passphrase

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("action", nargs="?", default="build",
                    choices=["build", "unlock", "pack", "encrypt-existing"])
action = parser.parse_args().action
keys = Path.home() / ".config" / "guobinzhao-cv"
archive = Path("source.zip.age")
outputs = {"cv_en": "main.pdf", "cv_ch": "main_ch.pdf"}


def password(name):
    path = keys / (name + ".txt")
    if not path.exists():
        raise SystemExit(f"Restore your password file first: {path}")
    value = path.read_text().strip()
    if not value:
        raise SystemExit(f"Empty password file: {path}")
    return value


source_key = password("source")
if archive.exists():
    previous = passphrase.decrypt(archive.read_bytes(), source_key)
if action == "unlock":
    if not archive.exists() or any(Path(d).exists() for d in outputs):
        raise SystemExit("Requires an archive and no existing CV source directories.")
    with zipfile.ZipFile(io.BytesIO(previous)) as z:
        for name in z.namelist():
            if Path(name).parts[0] not in outputs or ".." in Path(name).parts:
                raise SystemExit("Unexpected archive path")
        z.extractall()
    print("Restored both source directories.")
    raise SystemExit(0)

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for directory in outputs:
        root = Path(directory)
        if not (root / "main.tex").is_file():
            raise SystemExit("Missing sources. Run ./cv/build.sh unlock first.")
        for f in sorted(root.rglob("*")):
            if f.is_symlink():
                raise SystemExit(f"Unsupported symlink: {f}")
            if f.is_file() and (f.name == "latexmkrc" or f.suffix in
                                {".tex", ".sty", ".bib", ".cls", ".png", ".jpg", ".bst"}):
                z.write(f)

with TemporaryDirectory(dir=".") as tmp:
    stage = Path(tmp)
    encrypted = passphrase.encrypt(buf.getvalue(), source_key)
    if passphrase.decrypt(encrypted, source_key) != buf.getvalue():
        raise SystemExit("Source verification failed")
    (stage / archive).write_bytes(encrypted)
    if action != "pack":
        pdf_key = password("pdf")
        if pdf_key == source_key:
            raise SystemExit("Use different passwords for PDF and source.")
        for directory, output in outputs.items():
            if action == "build":
                subprocess.run(["latexmk", "-xelatex", "-interaction=nonstopmode",
                                "-halt-on-error", "main.tex"], cwd=directory, check=True)
            target = stage / output
            with pikepdf.open(Path(directory) / "main.pdf") as pdf:
                pages = len(pdf.pages)
                pdf.save(target, encryption=pikepdf.Encryption(
                    owner=secrets.token_hex(32), user=pdf_key, R=6, aes=True))
            try:
                with pikepdf.open(target):
                    raise SystemExit("PDF opens without password")
            except pikepdf.PasswordError:
                pass
            with pikepdf.open(target, password=pdf_key) as check:
                if len(check.pages) != pages or check.encryption.bits != 256:
                    raise SystemExit("PDF verification failed")
                print(output, pages, "pages verified")
    for file in stage.iterdir():
        file.replace(file.name)
print("Encrypted source verified")
