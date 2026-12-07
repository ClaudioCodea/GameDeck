"""
Crea el manifiesto y el parche de una versión (lo corre GitHub Actions al publicar).

  python scripts/parche.py <carpeta GameDeck> <versión> <manifest anterior o "-"> <carpeta de salida> [instalador]

Salida:
  manifest.json                    versión + SHA-256 y tamaño de cada archivo (+ del instalador)
  GameDeck-parche-desde-<X>.zip    solo los archivos que cambiaron desde la versión X, más cambios.json
                                   (qué archivos se reemplazan y cuáles se borran)
"""
import hashlib
import json
import os
import sys
import zipfile

# Archivos que crea el programa o el instalador en la carpeta: no son parte de la versión
SKIP = {"opciones.json", "unins000.exe", "unins000.dat", "LibreHardwareMonitor/LibreHardwareMonitor.config"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(root):
    files = {}
    for base, _, names in os.walk(root):
        for n in names:
            full = os.path.join(base, n)
            rel = os.path.relpath(full, root).replace("\\", "/")
            if rel in SKIP:
                continue
            files[rel] = {"sha256": sha256(full), "size": os.path.getsize(full)}
    return files


def main(root, version, prev_manifest, out, setup=None):
    os.makedirs(out, exist_ok=True)
    version = version.lstrip("v")
    files = scan(root)
    manifest = {"version": version, "archivos": files}
    if setup and os.path.exists(setup):
        manifest["instalador"] = {"nombre": os.path.basename(setup), "sha256": sha256(setup), "size": os.path.getsize(setup)}
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    print(f"manifest.json: {len(files)} archivos")

    if prev_manifest == "-" or not os.path.exists(prev_manifest):
        print("Sin versión anterior: no hay parche")
        return
    with open(prev_manifest, encoding="utf-8") as f:
        prev = json.load(f)
    old = prev.get("archivos", {})
    changed = [p for p, m in files.items() if old.get(p, {}).get("sha256") != m["sha256"]]
    removed = [p for p in old if p not in files]
    name = f"GameDeck-parche-desde-{prev['version']}.zip"
    with zipfile.ZipFile(os.path.join(out, name), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("cambios.json", json.dumps({"desde": prev["version"], "hasta": version,
                                               "archivos": {p: files[p] for p in changed}, "borrar": removed}, indent=1))
        for p in changed:
            z.write(os.path.join(root, p), "archivos/" + p)
    size = os.path.getsize(os.path.join(out, name))
    print(f"{name}: {len(changed)} archivos cambiados, {len(removed)} borrados, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(*sys.argv[1:])
