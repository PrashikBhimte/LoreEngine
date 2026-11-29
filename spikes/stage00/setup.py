from setuptools import setup

setup(
    name="loreengine-stage00",
    version="0.0.0",
    options={
        "build_apps": {
            "console_apps": {"loreengine-stage00": "probe.py"},
            "platforms": ["win_amd64"],
            "requirements_path": "requirements.txt",
            "use_optimized_wheels": False,
            "plugins": ["pandagl"],
            "include_patterns": ["sample.txt"],
            "include_modules": {"loreengine-stage00": ["behavior"]},
        }
    },
)
