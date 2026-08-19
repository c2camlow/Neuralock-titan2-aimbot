from dataclasses import dataclass, field

AIM_KEYS = {
    "Right Click": 0x02,
    "Left Click": 0x01,
    "Side Button 1": 0x05,
    "Side Button 2": 0x06,
    "Left Alt": 0x12,
    "Left Shift": 0xA0,
    "Left Ctrl": 0xA2,
    "Caps Lock": 0x14,
}

TOGGLE_KEYS = {
    "Insert": 0x2D,
    "Home": 0x24,
    "End": 0x23,
    "Delete": 0x2E,
    "F1": 0x70,
    "F2": 0x71,
    "F3": 0x72,
    "F4": 0x73,
    "F5": 0x74,
    "F6": 0x75,
}


@dataclass
class AimbotConfig:
    model_path: str = "best_PfYipLn.onnx"
    confidence: float = 0.45
    device: str = "0"

    fov: int = 320
    sensitivity: float = 0.55
    smooth_factor: float = 0.42
    aim_key: str = "Right Click"
    head_offset: float = 0.30

    triggerbot_enabled: bool = False
    trigger_delay: float = 0.06
    trigger_zone: int = 18

    use_vigem: bool = False
    use_titan: bool = False
    titan_port: str = ""
    toggle_key: str = "Insert"

    screen_width: int = 1920
    screen_height: int = 1080

    target_classes: list = field(default_factory=lambda: [0])

    @property
    def aim_key_code(self) -> int:
        return AIM_KEYS.get(self.aim_key, 0x02)

    @property
    def toggle_key_code(self) -> int:
        return TOGGLE_KEYS.get(self.toggle_key, 0x2D)
