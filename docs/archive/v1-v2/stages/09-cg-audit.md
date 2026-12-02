# Stage 09 NVIDIA Cg evidence

Downloaded the [official 3.1.0013 Windows installer](https://developer.nvidia.com/cg-toolkit-download), verified its Windows Authenticode signature, and extracted it as data without installing the toolkit. Installer SHA-256 is `0039b4a3d6f2d4c57eebe11e425ddb73d0b74ac917848fd97821a3a5b776ba31`.

| Official x64 binary | SHA-256, identical to Stage 00 export |
| --- | --- |
| cg.dll | `124c758001dd52bd6ef04db670fe93b2107c7d4c9930eed805b766f30418e8fd` |
| cgGL.dll | `4966d2f0eb64cd2802c22ede9ee73f3ae053eb24b47a9babe3bd41dbdf005caf` |

The installer includes `app/docs/license.txt`. Its SHA-256 is `d3f6819ad88a5a5f2497cf792160b194122e9083e0645d48ae9be020d9d2fed7`. Sections 1.1 and 2.1 identify the customer as the downloader and grant non-exclusive, worldwide, royalty-free, non-transferable rights, including distribution. Section 2.1.2 requires unmodified compiler and runtime binaries except for compression and decompression. Section 4 requires preserving NVIDIA's proprietary notices. The [release notes, section 1.6](https://developer.download.nvidia.com/cg/Cg_3.1/Cg-3.1_April2012_ReleaseNotes.pdf) identify the grant as intended for redistribution with applications.

The matching DLLs are eligible for consideration under these terms. Before shipping them, the publisher should obtain the official package under its own account or identity, review and comply with its terms, and bundle the applicable license and notices. Record hashes again against the final export. Other binaries, assets and licenses remain subject to the full Stage 09 gate.
