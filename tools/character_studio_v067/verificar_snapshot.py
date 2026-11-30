import hashlib
import json
import os
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = Path(os.environ.get(
    "FUGA_RECOVERY_SOURCE",
    Path.home() / "OneDrive" / "Documentos" / "FUGA" / "Meshy" / "FUGA_Backups"
    / "V067_Recuperacao" / "FUGA_V067_Recovery_20261129_190509_366238",
))
SNAPSHOT = ROOT / "snapshot"


def inventory(root):
    return {path.relative_to(root).as_posix(): path
            for path in root.rglob("*") if path.is_file()}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    pending = path.with_suffix(".partial")
    with pending.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    for attempt in range(8):
        try:
            pending.replace(path)
            break
        except PermissionError:
            if attempt == 7:
                raise
            time.sleep(0.15 * (attempt + 1))


def verify():
    original, copy = inventory(SOURCE), inventory(SNAPSHOT)
    if not original or original.keys() != copy.keys():
        raise RuntimeError("Inventarios da origem e da copia diferentes")
    hashes = {}
    log = ROOT / "verificacao.log"
    with log.open("a", encoding="utf-8", buffering=1) as stream:
        stream.write("Iniciando verificacao integral\n")
        for name, path in sorted(original.items()):
            source_hash = digest(path)
            if digest(copy[name]) != source_hash:
                stream.write(f"Divergencia: {name}\n")
                raise RuntimeError(f"SHA256 divergente: {name}")
            hashes[name] = {"sha256": source_hash, "bytes": path.stat().st_size}
            if len(hashes) % 250 == 0:
                stream.write(f"{len(hashes)}/{len(original)} verificados\n")
        if inventory(SOURCE).keys() != original.keys():
            raise RuntimeError("Inventario da origem mudou durante verificacao")
        write_json(ROOT / "snapshot_sha256.json", hashes)
        stream.write(f"Concluido: {len(hashes)} arquivos\n")
    print(f"Snapshot verificado: {len(hashes)} arquivos")


if __name__ == "__main__":
    verify()
