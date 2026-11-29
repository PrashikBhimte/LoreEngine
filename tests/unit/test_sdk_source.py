import pytest

from loreengine.runtime.components import ScriptBinding
from loreengine.sdk import exposed
from loreengine.sdk.source import describe_source


def test_source_description_does_not_execute_top_level_code():
    properties = describe_source(
        "raise RuntimeError('must not execute')\n"
        "class Script(Behaviour):\n"
        "    speed = exposed(45.0, minimum=-360, maximum=360)\n"
        "    enabled: bool = exposed(True)\n"
    )
    assert properties["speed"].validate(90) == 90.0
    assert properties["enabled"].default is True
    with pytest.raises(ValueError, match="at most"):
        properties["speed"].validate(361)
    with pytest.raises(TypeError, match="bool"):
        properties["enabled"].validate(1)
    with pytest.raises(ValueError, match="invalid exposed property"):
        describe_source("class Script(Behaviour):\n    speed = exposed(get_speed())")
    with pytest.raises(ValueError, match="finite"):
        exposed(float("nan"))
    with pytest.raises(ValueError, match="unique"):
        ScriptBinding("scripts/item.py", (("speed", 1), ("speed", 2)))
