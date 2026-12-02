# Dependency inventory and release obligations

Use this inventory with the active [commercial dependency policy](LICENSE_POLICY.md). Keep separate development, editor, AI/model and shipped-runtime inventories. Before adding or shipping a dependency or model, verify its exact version, binaries, transitive terms, notices, source or replacement obligations and commercial-use rights. Record asset authorship, source, attribution and redistribution rights; distinguish game embedding from reusable editor asset redistribution. Every release candidate needs a recursive native inventory, SBOM, notices, credits and a review of the exact payload. Unresolved rights block commercial distribution. Automated checks are evidence, not legal approval. Check current store rules and AI-content disclosures before publishing.
## Stage 00 candidate inventory

| Component | Candidate version and boundary | Upstream evidence and obligations |
| --- | --- | --- |
| Panda3D | 1.10.16, runtime | BSD-3-Clause for Panda3D itself. Retain notices and disclaimer. Inventory bundled native libraries separately. [Tagged license](https://github.com/panda3d/panda3d/blob/v1.10.16/LICENSE) |
| CPython | 3.13.7 host, 3.13.11 Windows DLL in frozen sample | PSF-2.0 and historical/component terms. Preserve the applicable notices and review bundled libraries. [Python license](https://docs.python.org/3.13/license.html) |
| Bullet | Native Panda3D binding reports 2.84 | Zlib. The stock candidate includes the tagged license. [Bullet 2.84 license](https://github.com/bulletphysics/bullet3/blob/2.84/LICENSE.txt) |
| Qt Essentials / Shiboken | 6.8.3, editor spike | Review LGPL-3.0-only terms for the selected modules, their alternative licenses, third-party notices, corresponding source, replacement and reverse-engineering rights before editor redistribution. [Qt for Python license texts](https://doc.qt.io/qtforpython-6/licenses.html) |
| OpenAL Soft | Audio adapter observed in dev wheel, absent from sample payload | Upstream LGPL terms. Exact binary provenance and version remain unresolved for a future audio-enabled runtime. [OpenAL Soft COPYING](https://github.com/kcat/openal-soft/blob/master/COPYING) |
| NVIDIA Cg | 3.1.0013 Windows x64, `cg.dll` and `cgGL.dll` | Proprietary legacy toolkit. The Stage 00 copies hash-match the official installer. The included license grants royalty-free redistribution for unmodified binaries with NVIDIA notices retained. Recheck the final payload and publisher compliance. [Cg audit](docs/archive/v1-v2/stages/09-cg-audit.md) |
| OpenSSL | 3.0.18, `libcrypto-3.dll` in sample payload | Apache-2.0. Preserve applicable license and notices and identify the exact binary provenance. [OpenSSL 3.0.18 license](https://github.com/openssl/openssl/blob/openssl-3.0.18/LICENSE.txt) |
| Microsoft runtime | MSVCP140, VCRUNTIME140 and API-set DLLs in sample payload | Proprietary. Determine exact provenance, redistributable files and conditions before release. |
| glTF tooling and optional PBR runtime | panda3d-gltf 1.3.0 and panda3d-simplepbr 0.13.1 | Both declare BSD-3-Clause and include license files. The glTF importer is used in project scenes. SimplePBR is used only for projects opting into the V3 PBR pipeline; its notice must accompany those game exports. Audit the exact frozen payload before distribution. Stage 03 bundled assets record provenance and do not imply approval of commercial export. |
| Tooling | See pinned development requirements, plus pip 25.2 | pytest and pluggy and iniconfig use MIT. setuptools and colorama use MIT. packaging offers Apache-2.0 or BSD-2-Clause. typing_extensions uses PSF-2.0. pip uses MIT with separate vendored notices. |

The generated Stage 03 pyramid, checker and tone are original project fixtures. [Fixture license](docs/stages/03-fixture-license.md)

The Stage 05 room and generated key, door and switch WAV cues are original project fixtures. [Fixture license](docs/stages/05-fixture-license.md)

The 6.8.3 Qt and Shiboken wheels declare LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only in metadata and install a `LicenseRef-Qt-Commercial.txt` file. That file does not establish LGPL compliance. The LGPL text and module terms must be checked against the exact editor redistribution payload.

Commercial release requires final payload provenance, recursive native inventory, notices and applicable redistribution obligations. Capture hashes, an SBOM and corresponding source information for redistribution candidates before approving them.

## Stage 09 test exporter

The stock Windows test candidate uses the pinned Panda3D 1.10.16 wheel and includes the verified Cg DLLs, Panda3D/Bullet/OpenGL, CPython 3.13.11, and OpenSSL 3.0.18. License texts for Cg, CPython and OpenSSL live under `licenses/`. The exporter also copies the Panda3D wheel notice and applicable installed Python package notices into each build. It generates project asset credits from saved provenance. Qt, Ollama and model weights stay outside the game payload.

The local-test profile still bundles the wheel's Microsoft runtime files. The release review profile excludes its app-local VC runtime binaries and UCRT forwarders and uses Microsoft's x64 runtime as a separately installed prerequisite. Local native launch confirmed the operating system supplied all three VC runtime DLLs. The user passed the clean VM retest and provided publisher sign-off for that exact candidate. [Microsoft deployment guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) · [Stage 09 evidence](docs/archive/v1-v2/stages/09-release-evidence.md)

The V2 editor package is a distinct payload. Its exact redistribution review remains pending; the game export sign-off does not cover it. See `ROADMAP.md`.

## Stage 07 editor-only inference

- Ollama is a separate optional local installation. Its upstream application is MIT-licensed. [Ollama license](https://github.com/ollama/ollama/blob/main/LICENSE)
- The supported model is qwen2.5-coder:1.5b, Q4_K_M. The Ollama catalog shows artifact d7372fd82851 and Apache-2.0. The upstream Qwen weights also declare Apache-2.0. Neither the model nor Ollama is bundled in LoreEngine. [Ollama model card](https://ollama.com/library/qwen2.5-coder:1.5b) · [Upstream weights](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct)

## Stage 14 Windows audio

The runtime loads Windows system XAudio2 2.9 from System32 through CPython's `ctypes`. Export inventory records this operating system component. The pinned Panda3D deploy wheel supplies `_ctypes.pyd` and its `libffi-8.dll` dependency. The packaged CPython 3.13.11 notice includes the libffi copyright and permissive terms. The Assets audition control uses Windows system WAV playback. [Microsoft XAudio2 versions](https://learn.microsoft.com/en-us/windows/win32/xaudio2/xaudio2-versions) · [Windows SDK header](https://github.com/microsoft/win32metadata/blob/main/generation/WinSDK/RecompiledIdlHeaders/um/xaudio2.h)
