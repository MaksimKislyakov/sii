"""Portable CSV archive, preserving all provenance and rule assignments."""

import csv
import io
import json
from zipfile import ZIP_DEFLATED, ZipFile


def export_csv_archive(snapshot):
    output = io.BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in ("agents", "sources", "variables", "facts", "rules", "archived_rules"):
            items = snapshot.get(name, [])
            fields = list(dict.fromkeys(key for item in items for key in item))
            if not fields:
                fields = ["id"]
            text = io.StringIO(newline="")
            writer = csv.DictWriter(text, fieldnames=fields)
            writer.writeheader()
            for item in items:
                row = {}
                for key, value in item.items():
                    if isinstance(value, (dict, list, bool)):
                        value = json.dumps(value, ensure_ascii=False)
                    # Prevent spreadsheet formula execution when opening exported text.
                    if isinstance(value, str) and value.startswith(
                        ("=", "+", "-", "@", "\t", "\r")
                    ):
                        value = "'" + value
                    row[key] = value
                writer.writerow(row)
            archive.writestr(f"{name}.csv", text.getvalue().encode("utf-8-sig"))
        archive.writestr(
            "domain.json", json.dumps(snapshot["domain"], ensure_ascii=False, indent=2)
        )
        archive.writestr(
            "README.txt",
            "CSV files are UTF-8 with BOM. Nested conditions and conclusions are JSON. Text that could be interpreted as a spreadsheet formula is prefixed with an apostrophe.\n",
        )
    return output.getvalue()
