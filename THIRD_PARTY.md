# Dependency inventory
## Stage 00 candidate inventory

| Component | Candidate version and boundary | Upstream evidence and obligations |
| --- | --- | --- |
| Panda3D | 1.10.16, runtime | BSD-3-Clause for Panda3D itself. Retain notices and disclaimer. Inventory bundled native libraries separately. [Tagged license](https://github.com/panda3d/panda3d/blob/v1.10.16/LICENSE) |
| CPython | 3.13.7 host, 3.13.11 Windows DLL in frozen sample | PSF-2.0 and historical/component terms. Preserve the applicable notices and review bundled libraries. [Python license](https://docs.python.org/3.13/license.html) |
| Bullet | Native Panda3D binding, embedded version unresolved | Zlib. Preserve applicable source notices and identify modified sources. [Bullet license](https://github.com/bulletphysics/bullet3/blob/master/LICENSE.txt) |
| Qt Essentials / Shiboken | 6.8.3, editor spike | Review LGPL-3.0-only terms for the selected modules, their alternative licenses, third-party notices, corresponding source, replacement and reverse-engineering rights before editor redistribution. [Qt for Python license texts](https://doc.qt.io/qtforpython-6/licenses.html) |
| OpenAL Soft | Audio adapter observed in dev wheel, absent from sample payload | Upstream LGPL terms. Exact binary provenance and version remain unresolved for a future audio-enabled runtime. [OpenAL Soft COPYING](https://github.com/kcat/openal-soft/blob/master/COPYING) |
| NVIDIA Cg | 3.1.0013, `cg.dll` and `cgGL.dll` in sample payload | Proprietary legacy toolkit. Exact redistribution rights and approval are unresolved. Prefer evaluating a Cg-free, GLSL-only Panda3D build before commercial export. [NVIDIA Cg Toolkit](https://developer.nvidia.com/cg-toolkit/) |
| OpenSSL | 3.0.18, `libcrypto-3.dll` in sample payload | Apache-2.0. Preserve applicable license and notices and identify the exact binary provenance. [OpenSSL 3.0.18 license](https://github.com/openssl/openssl/blob/openssl-3.0.18/LICENSE.txt) |
| Microsoft runtime | MSVCP140, VCRUNTIME140 and API-set DLLs in sample payload | Proprietary. Determine exact provenance, redistributable files and conditions before release. |
| glTF tooling | panda3d-gltf 1.3.0 and simplepbr 0.13.1, development and editor asset import | Both declare BSD-3-Clause and include license files. The Stage 00 frozen sample excludes the importer. Stage 03 bundled assets record provenance and do not imply approval of commercial export. |
| Tooling | See pinned development requirements, plus pip 25.2 | pytest and pluggy and iniconfig use MIT. setuptools and colorama use MIT. packaging offers Apache-2.0 or BSD-2-Clause. typing_extensions uses PSF-2.0. pip uses MIT with separate vendored notices. |

The generated Stage 03 pyramid, checker and tone are original project fixtures. [Fixture license](docs/stages/03-fixture-license.md)

The Stage 05 room and generated key, door and switch WAV cues are original project fixtures. [Fixture license](docs/stages/05-fixture-license.md)

The 6.8.3 Qt and Shiboken wheels declare LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only in metadata and install a `LicenseRef-Qt-Commercial.txt` file. That file does not establish LGPL compliance. The LGPL text and module terms must be checked against the exact editor redistribution payload.

Commercial release remains blocked on Cg, exact artifact provenance, recursive native inventory, notices and applicable redistribution obligations. Capture hashes, SBOM and corresponding source information for redistribution candidates before approving them.

## Stage 07 editor-only inference

- Ollama is a separate optional local installation. Its upstream application is MIT-licensed. [Ollama license](https://github.com/ollama/ollama/blob/main/LICENSE)
- The supported model is qwen2.5-coder:1.5b, Q4_K_M. The Ollama catalog shows artifact d7372fd82851 and Apache-2.0. The upstream Qwen weights also declare Apache-2.0. Neither the model nor Ollama is bundled in LoreEngine. [Ollama model card](https://ollama.com/library/qwen2.5-coder:1.5b) · [Upstream weights](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct)
