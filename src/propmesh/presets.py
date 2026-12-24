"""Declarative modular urban, architectural & sci-fi prop presets for propmesh."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PropPreset:
    key: str
    title: str
    prop_class: str
    tagline: str
    default_azimuth: float
    default_pitch: float
    accent_hex: str
    nominal_size_m: float


PRESET_LIST: tuple[PropPreset, ...] = (
    PropPreset(
        key="cyber-streetlight",
        title="Cyber Streetlight",
        prop_class="URBAN FURNITURE / NEON INFRASTRUCTURE",
        tagline="Cantilevered futuristic streetlamp, glowing LED fixture, holographic signage bracket & junction box",
        default_azimuth=32.0,
        default_pitch=12.0,
        accent_hex="#22d3ee",
        nominal_size_m=6.5,
    ),
    PropPreset(
        key="vending-kiosk",
        title="Vending Kiosk",
        prop_class="JAPANESE STREET RETAIL / KIOSK",
        tagline="Glowing drink vending machine under a covered street kiosk with illuminated display panel & awning",
        default_azimuth=28.0,
        default_pitch=14.0,
        accent_hex="#fb7185",
        nominal_size_m=2.8,
    ),
    PropPreset(
        key="shipping-container",
        title="Shipping Container",
        prop_class="INDUSTRIAL LOGISTICS / 20-FT ISO",
        tagline="Corrugated 20-ft ISO cargo container with ribbed walls, corner castings & lock-bar doors",
        default_azimuth=40.0,
        default_pitch=18.0,
        accent_hex="#f59e0b",
        nominal_size_m=6.06,
    ),
    PropPreset(
        key="torii-lantern",
        title="Torii & Lanterns",
        prop_class="TRADITIONAL JAPANESE SHRINE ARCHITECTURE",
        tagline="Vermilion Myojin torii gate flanked by carved stone toro lanterns with warm glowing paper cores",
        default_azimuth=18.0,
        default_pitch=10.0,
        accent_hex="#f97316",
        nominal_size_m=5.0,
    ),
    PropPreset(
        key="mars-solar-tower",
        title="Mars Solar Tower",
        prop_class="COLONIAL MARTIAN POWER & COMMS",
        tagline="Vertical solar-concentrator & comms relay tower with angled PV wings and glowing beacon",
        default_azimuth=140.0,
        default_pitch=18.0,
        accent_hex="#fbbf24",
        nominal_size_m=9.0,
    ),
    PropPreset(
        key="hydroponic-pod",
        title="Hydroponic Pod",
        prop_class="SCI-FI AGRICULTURE / PRESSURIZED POD",
        tagline="Transparent-ribbed pressurized grow pod with tiered glowing grow-light trays & greenery",
        default_azimuth=36.0,
        default_pitch=16.0,
        accent_hex="#a3e635",
        nominal_size_m=4.0,
    ),
)

PRESETS: dict[str, PropPreset] = {p.key: p for p in PRESET_LIST}


def list_presets() -> list[PropPreset]:
    return list(PRESET_LIST)


def get_preset(key: str) -> PropPreset:
    if key not in PRESETS:
        valid = ", ".join(PRESETS)
        raise ValueError(f"Unknown preset {key!r}. Valid presets: {valid}")
    return PRESETS[key]
