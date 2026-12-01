"""Windows system XAudio2 2.9 playback. All calls belong to the runtime thread."""

import ctypes as ct
import sys

from loreengine.assets.wav import read_pcm


UINT = ct.c_uint32
PTR = ct.c_void_p
HRESULT = ct.c_int32
SYSTEM32 = 0x800

# Vtable offsets and packed structures come from the Windows SDK xaudio2.h.
RELEASE = 2
CREATE_SOURCE_VOICE = 5
CREATE_MASTERING_VOICE = 7
SET_VOLUME = 12
DESTROY_VOICE = 18
START = 19
STOP = 20
SUBMIT_SOURCE_BUFFER = 21
END_OF_STREAM = 0x40
LOOP_INFINITE = 255
DEFAULT_PROCESSOR = 1
GAME_EFFECTS = 6


class WaveFormat(ct.Structure):
    _pack_ = 1
    _fields_ = [
        ("tag", ct.c_uint16), ("channels", ct.c_uint16), ("rate", UINT),
        ("bytes_per_second", UINT), ("alignment", ct.c_uint16),
        ("bits", ct.c_uint16), ("extra", ct.c_uint16),
    ]


class AudioBuffer(ct.Structure):
    _pack_ = 1
    _fields_ = [
        ("flags", UINT), ("length", UINT), ("data", ct.c_char_p),
        ("play_begin", UINT), ("play_length", UINT), ("loop_begin", UINT),
        ("loop_length", UINT), ("loop_count", UINT), ("context", PTR),
    ]


def _method(instance, offset, result, *parameters):
    table = ct.cast(instance, ct.POINTER(ct.POINTER(PTR))).contents
    return ct.WINFUNCTYPE(result, PTR, *parameters)(table[offset])


def _check(result, operation):
    if result < 0:
        raise RuntimeError(f"Windows audio {operation} failed (0x{result & 0xFFFFFFFF:08X}).")


def _volume(voice, gain):
    _check(_method(voice, SET_VOLUME, HRESULT, ct.c_float, UINT)(voice, gain, 0), "gain change")


class AudioMixer:
    """A music voice and an effects voice routed through a master gain."""

    def __init__(self):
        self._engine = PTR()
        self._master = PTR()
        self._voices = {}
        self._gains = dict(master=1.0, music=1.0, effects=1.0)
        self._com = None
        self._paused = False

    def _open(self):
        if self._engine:
            return
        if sys.platform != "win32":
            raise RuntimeError("WAV playback requires Windows with XAudio2 2.9.")
        library = ct.WinDLL("xaudio2_9.dll", winmode=SYSTEM32)
        com = ct.WinDLL("ole32.dll", winmode=SYSTEM32)
        # Qt may already have initialized the calling thread as STA.
        initialize = com.CoInitializeEx
        initialize.argtypes = (PTR, UINT)
        initialize.restype = HRESULT
        result = initialize(None, 0)
        if result != -2147417850:  # RPC_E_CHANGED_MODE
            _check(result, "COM initialization")
            self._com = com
        try:
            create = library.XAudio2Create
            create.argtypes = (ct.POINTER(PTR), UINT, UINT)
            create.restype = HRESULT
            _check(create(ct.byref(self._engine), 0, DEFAULT_PROCESSOR), "initialization")
            create_master = _method(self._engine, CREATE_MASTERING_VOICE, HRESULT, ct.POINTER(PTR),
                                    UINT, UINT, UINT, ct.c_wchar_p, PTR, ct.c_int)
            _check(create_master(self._engine, ct.byref(self._master), 0, 0, 0, None, None, GAME_EFFECTS),
                   "output device initialization")
            _volume(self._master, self._gains["master"])
        except BaseException:
            self.close()
            raise

    def play(self, path, bus, *, loop=False):
        channels, width, rate, samples = read_pcm(path)
        self._open()
        alignment = channels * width
        format_ = WaveFormat(1, channels, rate, rate * alignment, alignment, width * 8, 0)
        voice = PTR()
        create = _method(self._engine, CREATE_SOURCE_VOICE, HRESULT, ct.POINTER(PTR),
                         ct.POINTER(WaveFormat), UINT, ct.c_float, PTR, PTR, PTR)
        _check(create(self._engine, ct.byref(voice), ct.byref(format_), 0, 1.0, None, None, None),
               "source voice creation")
        try:
            buffer = AudioBuffer(END_OF_STREAM, len(samples), samples, loop_count=LOOP_INFINITE if loop else 0)
            submit = _method(voice, SUBMIT_SOURCE_BUFFER, HRESULT, ct.POINTER(AudioBuffer), PTR)
            _check(submit(voice, ct.byref(buffer), None), "buffer submission")
            _volume(voice, self._gains[bus])
            if not self._paused:
                self._set_voice_paused(voice, False)
        except BaseException:
            _method(voice, DESTROY_VOICE, None)(voice)
            raise
        self.stop(bus)
        # The sample bytes must remain alive until the native voice is destroyed.
        self._voices[bus] = (voice, samples)

    @staticmethod
    def _set_voice_paused(voice, paused):
        operation = STOP if paused else START
        _check(_method(voice, operation, HRESULT, UINT, UINT)(voice, 0, 0),
               "pause" if paused else "playback")

    def set_paused(self, paused):
        if self._paused == paused:
            return
        changed = []
        try:
            for voice, _ in self._voices.values():
                self._set_voice_paused(voice, paused)
                changed.append(voice)
        except RuntimeError:
            for voice in changed:
                self._set_voice_paused(voice, self._paused)
            raise
        self._paused = paused

    def stop(self, bus):
        previous = self._voices.pop(bus, None)
        if previous is not None:
            voice, _samples = previous
            _method(voice, DESTROY_VOICE, None)(voice)

    def set_gain(self, bus, gain):
        if bus not in self._gains:
            raise ValueError("Audio bus must be master, music or effects.")
        if type(gain) not in (int, float) or not 0 <= gain <= 1:
            raise ValueError("Audio gain must be a number from 0 to 1.")
        if bus == "master" and self._master:
            _volume(self._master, gain)
        elif bus in self._voices:
            _volume(self._voices[bus][0], gain)
        self._gains[bus] = float(gain)

    def get_gain(self, bus):
        if bus not in self._gains:
            raise ValueError("Audio bus must be master, music or effects.")
        return self._gains[bus]

    def close(self):
        for bus in tuple(self._voices):
            self.stop(bus)
        if self._master:
            _method(self._master, DESTROY_VOICE, None)(self._master)
            self._master = PTR()
        if self._engine:
            _method(self._engine, RELEASE, UINT)(self._engine)
            self._engine = PTR()
        if self._com is not None:
            uninitialize = self._com.CoUninitialize
            uninitialize.restype = None
            uninitialize()
            self._com = None
        self._paused = False
