#!/usr/bin/env python3
"""Create a factual Debian package/version/source/copyright inventory from a rootfs."""
import csv
import re
import sys
import tarfile
from pathlib import Path

def parse_control(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    packages = []
    for paragraph in re.split(r"\n\s*\n", text):
        fields = {}
        current = None
        for line in paragraph.splitlines():
            if line[:1] in (" ", "\t") and current:
                fields[current] += "\n" + line[1:]
            elif ":" in line:
                key, value = line.split(":", 1)
                current = key.lower()
                fields[current] = value.strip()
        if fields.get("status", "").endswith(" installed") and fields.get("package") and fields.get("version"):
            packages.append(fields)
    return packages

def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: generate-iso-package-inventory.py ROOTFS OUTPUT_DIR")
    rootfs, output = Path(sys.argv[1]), Path(sys.argv[2])
    status = rootfs / "var/lib/dpkg/status"
    if not status.is_file():
        raise SystemExit(f"Missing dpkg status database: {status}")
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    notices = []
    for pkg in sorted(parse_control(status), key=lambda p: p["package"]):
        name = pkg["package"]
        copyright_path = rootfs / "usr/share/doc" / name / "copyright"
        exists = copyright_path.is_file()
        source = pkg.get("source", name).split(" (", 1)[0]
        license_declarations = ""
        if exists:
            notice_text = copyright_path.read_text(encoding="utf-8", errors="replace")
            declared = sorted(set(re.findall(r"(?m)^License:\\s*(.+?)\\s*$", notice_text)))
            license_declarations = "; ".join(declared)
        rows.append({
            "package": name,
            "version": pkg["version"],
            "source": source,
            "architecture": pkg.get("architecture", ""),
            "copyright_notice": "present" if exists else "missing",
            "license_declarations": license_declarations,
            "copyright_path": f"/usr/share/doc/{name}/copyright" if exists else "",
        })
        if exists:
            notices.append((name, copyright_path))
    inventory = output / "packages.tsv"
    with inventory.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else [
            "package", "version", "source", "architecture", "copyright_notice", "license_declarations", "copyright_path"
        ], delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    archive = output / "copyright-notices.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for name, path in notices:
            tar.add(path, arcname=f"{name}/copyright", recursive=False)
    missing = sum(1 for row in rows if row["copyright_notice"] == "missing")
    report = output / "INVENTORY-README.txt"
    report.write_text(
        "Generated from /var/lib/dpkg/status inside the supplied ISO filesystem.squashfs.\n"
        f"Installed package records: {len(rows)}\n"
        f"Packages with a per-package copyright file: {len(notices)}\n"
        f"Packages without that exact copyright path: {missing}\n\n"
        "This is an evidence-gathering inventory, not an SPDX license conclusion. "
        "Review Debian copyright files, source availability, firmware, fonts, themes, "
        "icons, artwork, and non-package assets manually before distribution. "
        "A missing path is a review item, not proof of a license violation.\n",
        encoding="utf-8",
    )
    print(f"Inventory: {len(rows)} packages; {len(notices)} copyright files; {missing} missing.")
    if not rows:
        raise SystemExit("No installed packages found; refusing to produce an empty inventory.")

if __name__ == "__main__":
    main()
