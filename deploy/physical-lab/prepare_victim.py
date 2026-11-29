"""Create synthetic demonstration files in a new demo-data directory on the victim."""
import argparse
from pathlib import Path


FIXTURES = {
    "confidential/quarterly-report.txt": "Synthetic internal quarterly report.\n",
    "credentials/demo-passwords.txt": "Fictional credential record for the SOC demonstration.\n",
    "public/product-brochure.txt": "Public demonstration brochure.\n",
}


def prepare(document_root):
    root = document_root / "demo-data"
    root.mkdir()  # Refuse an existing directory, including a symlink.
    for relative_path, contents in FIXTURES.items():
        path = root / relative_path
        path.parent.mkdir(exist_ok=True)
        path.write_text(contents, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document_root", type=Path, help="Existing victim Nginx document root")
    prepare(parser.parse_args().document_root)
