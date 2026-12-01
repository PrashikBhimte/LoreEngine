"""Create two scratch projects and valid and truncated PCM WAV fixtures."""

import argparse
from math import pi, sin
from pathlib import Path
import shutil
import struct
import wave

from loreengine.assets.project import Project
from loreengine.runtime.demo import make_demo_scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    root = args.directory
    for suffix in ("Music", "Comparison"):
        project = Project.create(root / f"{suffix}-{root.name[-8:]}", make_demo_scene())
        print(f"{suffix} project: {project.root / 'project.json'}")
        if suffix == "Music":
            script = project.resolve("scripts/music.py")
            script.parent.mkdir()
            shutil.copyfile(Path(__file__).resolve().parents[1] / "examples/music.py", script)

    output = root / "music.wav"
    rate = 16000
    count = rate // 2
    with wave.open(str(output), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        for frequency in (262, 330, 392, 330) * 2:
            samples = (
                int(7000 * min(1, i / 250, (count - i) / 800) * sin(2 * pi * frequency * i / rate))
                for i in range(count)
            )
            stream.writeframes(struct.pack(f"<{count}h", *samples))
    (root / "truncated.wav").write_bytes(output.read_bytes()[:1000])
    print(f"Fixtures: {output} and {root / 'truncated.wav'}")


if __name__ == "__main__":
    main()
