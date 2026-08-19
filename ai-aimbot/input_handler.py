import ctypes
import struct
import time


INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("_union",)
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("_union", _INPUT_UNION),
    ]


class MouseDriver:
    def __init__(self):
        self.user32 = ctypes.windll.user32
        self._extra = ctypes.c_ulong(0)

    def move(self, dx: int, dy: int):
        inp = INPUT(type=INPUT_MOUSE)
        inp.mi = MOUSEINPUT(
            dx=dx, dy=dy, mouseData=0,
            dwFlags=MOUSEEVENTF_MOVE, time=0,
            dwExtraInfo=ctypes.pointer(self._extra),
        )
        self.user32.SendInput(1, ctypes.pointer(inp), ctypes.sizeof(inp))

    def click(self):
        down = INPUT(type=INPUT_MOUSE)
        down.mi = MOUSEINPUT(
            dx=0, dy=0, mouseData=0,
            dwFlags=MOUSEEVENTF_LEFTDOWN, time=0,
            dwExtraInfo=ctypes.pointer(self._extra),
        )
        self.user32.SendInput(1, ctypes.pointer(down), ctypes.sizeof(down))
        time.sleep(0.015)
        up = INPUT(type=INPUT_MOUSE)
        up.mi = MOUSEINPUT(
            dx=0, dy=0, mouseData=0,
            dwFlags=MOUSEEVENTF_LEFTUP, time=0,
            dwExtraInfo=ctypes.pointer(self._extra),
        )
        self.user32.SendInput(1, ctypes.pointer(up), ctypes.sizeof(up))

    def is_pressed(self, vk_code: int) -> bool:
        return bool(self.user32.GetAsyncKeyState(vk_code) & 0x8000)


class VigemController:
    def __init__(self):
        self.available = False
        self.gamepad = None
        try:
            import vgamepad as vg
            self._vg = vg
            self.gamepad = vg.VX360Gamepad()
            self.available = True
        except Exception:
            pass

    def move_stick(self, x: float, y: float):
        if not self.available:
            return
        x = max(-1.0, min(1.0, x))
        y = max(-1.0, min(1.0, y))
        self.gamepad.right_joystick_float(x_value_float=x, y_value_float=y)
        self.gamepad.update()

    def press_trigger(self):
        if not self.available:
            return
        self.gamepad.right_trigger_float(value_float=1.0)
        self.gamepad.update()
        time.sleep(0.04)
        self.gamepad.right_trigger_float(value_float=0.0)
        self.gamepad.update()

    def reset(self):
        if not self.available:
            return
        self.gamepad.reset()
        self.gamepad.update()


class TitanTwoController:
    HEADER = 0xFF
    IDX_RX = 9
    IDX_RY = 10
    IDX_R2 = 4
    OUTPUT_COUNT = 28

    def __init__(self):
        self.available = False
        self._serial = None
        self._state = [0] * self.OUTPUT_COUNT

    @staticmethod
    def list_ports() -> list[str]:
        try:
            from serial.tools import list_ports
            return [p.device for p in list_ports.comports()]
        except Exception:
            return []

    def connect(self, port: str, baud: int = 115200) -> bool:
        try:
            import serial as _serial
            self.disconnect()
            self._serial = _serial.Serial(port, baud, timeout=0.05)
            time.sleep(0.4)
            self.available = True
            return True
        except Exception:
            self.available = False
            return False

    def disconnect(self):
        if self._serial and self._serial.is_open:
            self.reset()
            self._serial.close()
        self._serial = None
        self.available = False

    def _send(self):
        if not self.available or not self._serial or not self._serial.is_open:
            return
        clamped = [max(-100, min(100, v)) for v in self._state]
        payload = struct.pack(f">{len(clamped)}b", *clamped)
        checksum = (self.HEADER + len(clamped) + sum(b for b in payload)) & 0xFF
        packet = bytes([self.HEADER, len(clamped)]) + payload + bytes([checksum])
        try:
            self._serial.write(packet)
        except Exception:
            pass

    def move_stick(self, x: float, y: float):
        self._state[self.IDX_RX] = int(max(-1.0, min(1.0, x)) * 100)
        self._state[self.IDX_RY] = int(max(-1.0, min(1.0, y)) * 100)
        self._send()

    def press_trigger(self):
        self._state[self.IDX_R2] = 100
        self._send()
        time.sleep(0.04)
        self._state[self.IDX_R2] = 0
        self._send()

    def reset(self):
        self._state = [0] * self.OUTPUT_COUNT
        self._send()


class InputHandler:
    def __init__(self):
        self.mouse = MouseDriver()
        self.vigem = VigemController()
        self.titan = TitanTwoController()

    def is_aim_key_pressed(self, vk_code: int) -> bool:
        return self.mouse.is_pressed(vk_code)

    def mouse_move(self, dx: int, dy: int):
        self.mouse.move(dx, dy)

    def mouse_click(self):
        self.mouse.click()

    def vigem_move(self, dx: float, dy: float, fov: int):
        half = fov / 2
        stick_x = dx / half
        stick_y = dy / half
        self.vigem.move_stick(stick_x, -stick_y)

    def vigem_trigger(self):
        self.vigem.press_trigger()

    def vigem_reset(self):
        self.vigem.reset()

    def titan_move(self, dx: float, dy: float, fov: int):
        half = fov / 2
        stick_x = dx / half
        stick_y = dy / half
        self.titan.move_stick(stick_x, stick_y)

    def titan_trigger(self):
        self.titan.press_trigger()

    def titan_reset(self):
        self.titan.reset()

    @property
    def vigem_available(self) -> bool:
        return self.vigem.available

    @property
    def titan_available(self) -> bool:
        return self.titan.available
