# Stage 09 redistribution follow-up

## Selected Windows candidate

Keep the pinned Panda3D 1.10.16 renderer with its [verified NVIDIA Cg files](09-cg-audit.md). The release review candidate uses Microsoft Visual C++ v14 x64 as a prerequisite obtained by the player directly from Microsoft. The game folder omits the three VC runtime DLLs and the app-local Universal CRT forwarders formerly copied from the wheel. Its SBOM identifies these omissions. A real native launch on the Windows development host loaded all three VC runtime DLLs from System32 version 14.52.37029.0 and exited cleanly. The earlier VM pass applies to the bundled-runtime candidate. [Microsoft prerequisite](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/)

```powershell
.\.venv\Scripts\python.exe -m loreengine.exporter.build <project-directory> <new-output-directory> --resolution 960 640 --system-vc-runtime
```

The final review candidate is under `build/stage09-release-evidence/final` in this workspace. Its SBOM SHA-256 is `2598ccf43f1b1aee58f034e7a78d58e8fe273137bed13b822527c97d6ba4b990`. For a clean-target retest, install Microsoft's x64 prerequisite on the test VM, disconnect networking and launch the copied folder. Check startup, key and door audio, then close. The same game remains playable offline after the prerequisite is installed.

## Native origin and notices

The user confirmed that the exact `final` candidate worked on their Windows VM after the prerequisite follow-up. This completes the candidate's clean-target retest.

If Windows reports that `VCRUNTIME140.dll` is missing, install the official [Microsoft Visual C++ v14 x64 prerequisite](https://aka.ms/vc14/vc_redist.x64.exe) **inside the VM** and restart if prompted. Copy the complete game folder from the shared drive to a local folder in the guest before retesting.

- The Windows x64 CPython 3.13.11 embeddable archive SHA-256 is `1ec066fb61ba5e8c73e29e048cd07c26850f74585e3a116005135b31b8004890`. All 15 matching native files in the stock prerequisite candidate were byte-identical to the official archive, including Python, `libffi-8.dll`, `libcrypto-3.dll`, `pyexpat.pyd`, and `winsound.pyd`. The shipped CPython notice is the Windows archive's complete notice, including component notices. [Official CPython archive](https://www.python.org/ftp/python/3.13.11/python-3.13.11-embed-amd64.zip)
- Panda3D identifies its embedded Bullet build as 2.84. The export includes that version's license. The wheel's Panda3D notice and exact per-file origin remain in the candidate. [Bullet 2.84 license](https://github.com/bulletphysics/bullet3/blob/2.84/LICENSE.txt)
- Prashik reviewed the Stage 09 evidence and notices, confirmed he has the rights to publish the game at this stage and approved the exact `final` candidate as publisher. Recomputed the SBOM checksum and compared all 48 listed files against the recorded inventory. This sign-off applies to that candidate and its documented Windows prerequisite.

## Cg-free comparison

Two official Windows development wheels were checked. The 1.11.0.dev3917 master build still included Cg. The 1.11.0.dev3895+shaderpipeline.269 build passed the exporter's Cg-free DLL and PE import checks. SHA-256 for the latter is `d26fac2a19b4806f168c9a5292b41cb0a67b090792133a5f799d783b4a2f270c`. Its frozen game launched the narrative room and exited normally. [Panda3D build archive](https://archive.panda3d.org/simple/panda3d/)

The [render probe](../../tools/stage09_render_probe.py) rendered the same lit, fogged room at 320 × 240 on both wheels. The alternate was unpacked into an isolated import path. Four of 76,800 pixels differed. The alternate reported OpenGL error 0x502 on the first run. A repeat returned the same frame hash without that error. Keep the stable, VM-tested stock renderer as the baseline. The experimental wheel remains evaluation evidence.
