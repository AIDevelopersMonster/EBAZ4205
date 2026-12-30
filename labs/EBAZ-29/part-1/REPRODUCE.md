# Reproduction contract • EBAZ-29 part 1

Start in this folder with Python 3.8+ and dtc. No network or board is needed for replay. Read README.md and BOARD_RU.md. Run python3 repeat.py, then python3 -B test_lab.py. Require exit status 0. First stdout line of repeat.py is a fresh directory, then JSON. Read result.json there. Check source=sanitized, nodes=60, properties=358, roundtrip=true and tree_sha256 equal to sample/tree.sha256. Do not compare the sanitized fixture to the private board digest.

The tree fingerprint uses SHA256 of compact sorted-key JSON [nodes,reservations,boot_cpu,last_compatible_version]. Nodes map absolute paths to property names to lowercase hex bytes. The sample hash covers this representation, not the DTS text. Structure ordering and padding are excluded. Roundtrip compares both rebuilt trees to input. This is a comparator for the observed v17 layout, not a general DT validator or hardware test.

For private input use python3 repeat.py FILE.dtb [--snapshot DT.json]. The optional raw KonSol DT snapshot must contain nodes. Ignore only name fields absent from the source at the same path. Compare private reports with board-result.json only for that same input. Hash and size arrays are ordered input, rebuilt, padded. Never publish generated private files. A successful replay does not establish PL identity, bootability, or equivalence to NAND.

Resume at 29.2.3 live alias checks, then memory line 21. Keep the system read-only. Do not flash or boot the teaching sample. No YouTube ID supplied at publication.

