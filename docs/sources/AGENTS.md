# Required pronunciation workflow

For workbook and My Weird School pronunciation, follow `references/PRONUNCIATION_CANVAS_CONTRACT.md` and the machine-readable `assets/pronunciation-canvas/profile.json`. Use the reference Canvas queue from that directory for every new production or continuation HTML. Keep unit identities and the English source unchanged. Apply Gacrux, one clip per item, 20 items per unit and no more than 1,000 items per self-contained execution HTML. A successful unit produces its own ZIP and both indexes. Keep completed unit ZIPs when resuming.

Run `python scripts/verify_pronunciation_canvas.py` before publishing a template. The handbook builder runs it automatically. Apply completed unit ZIPs to the listening site only after its manifest and actual audio pass the release checks. Changes to the required voice, unit size, output format, or queue require an explicit instruction from the project owner. Keep the existing audiobook drama workflow separate.
