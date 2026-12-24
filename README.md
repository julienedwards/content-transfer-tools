# Content Transfer Tools

Privacy-safe, standard-library-only Python utilities for moving, validating, and organizing content between systems. Files are read locally; nothing is uploaded. A manifest stores only relative paths, sizes, extensions, and SHA-256 digests, so a transfer can be verified at the destination without sharing file contents.

## Quick start

Requires Python 3.10+. No dependencies to install.

```sh
# 1. Inventory the source before anything moves
python3 content_transfer.py inventory ./source -o manifest.json

# CSV instead of JSON
python3 content_transfer.py inventory ./source --format csv -o manifest.csv

# 2. Copy to a staging area (never move originals first), then verify
python3 content_transfer.py verify ./destination manifest.json
# exit 0 = all present and unchanged; exit 1 = missing or changed files

# 3. Find exact duplicates by content hash
python3 content_transfer.py duplicates ./source
```

`verify` prints JSON with `missing`, `extra`, `changed`, and `ok` path lists. `inventory` skips `.git`, `__pycache__`, `.venv`, `node_modules`, and symlinks.

## Transfer workflow

1. Inventory the source and record checksums.
2. Copy to a staging area — never move originals first.
3. Validate counts, sizes, and checksums at the destination with `verify`.
4. Apply naming and metadata conventions.
5. Log the result and archive the manifest as the transfer record.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

## Privacy rules

This repository contains code, templates, and synthetic examples only. Never commit private content, credentials, access tokens, client material, or personal data. Keep real inventories and transfer logs in a private system — note that a manifest still reveals file names and sizes.

## Roadmap

- [x] Inventory and checksum manifest (JSON/CSV)
- [x] Duplicate detection by SHA-256
- [x] Destination verification (missing / changed / extra)
- [ ] Naming-convention checker
- [ ] Transfer log template
- [ ] Resume support for very large trees

## License

MIT — see [LICENSE](LICENSE).
