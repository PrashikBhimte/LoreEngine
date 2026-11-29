"""Map physical press/release events to held runtime actions."""


class InputState:
    def __init__(self, bindings: dict[str, str]):
        self.bindings = dict(bindings)
        self._held: set[str] = set()

    def press(self, key: str) -> None:
        if key in self.bindings:
            self._held.add(key)

    def release(self, key: str) -> None:
        self._held.discard(key)

    def active(self, action: str) -> bool:
        return any(self.bindings[key] == action for key in self._held)

    def axis(self, positive: str, negative: str) -> int:
        return self.active(positive) - self.active(negative)

    def clear(self) -> None:
        self._held.clear()
