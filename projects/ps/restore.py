"""Rebuild only the exact Stage40 field study. Never overwrite another file."""
from pathlib import Path
from hashlib import sha256
import zipfile, io

root = Path(__file__).resolve().parent
target = root / "Warehouse40_PLC.psz"
payload = target.read_bytes() if target.exists() else b"".join(
    (root / f"{target.name}.part{i}").read_bytes() for i in (1, 2, 3)
)
if len(payload) != 27558713 or sha256(payload).hexdigest() != "fc8093e8ac86408dbb64fcb2f42697cc6b51406398a340c5a1cd65c5c3b8f383":
    raise SystemExit("Wrong model or incomplete transfer")
with zipfile.ZipFile(io.BytesIO(payload)) as archive:
    if len(archive.infolist()) != 316 or archive.testzip():
        raise SystemExit("Damaged PSZ")
if not target.exists():
    with target.open("xb") as f:
        f.write(payload)
print("OK", target.name, len(payload), sha256(payload).hexdigest())
