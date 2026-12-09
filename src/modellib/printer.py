"""The printer the library checks models against."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Printer:
    name: str
    plate_mm: tuple[float, float, float]  # X, Y, Z that can be printed
    toolheads: int  # colors or materials in one print
    nozzle_mm: float


# Snapmaker U1, from https://www.snapmaker.com/snapmaker-u1/specs
U1 = Printer(name="Snapmaker U1", plate_mm=(270.0, 270.0, 270.0), toolheads=4, nozzle_mm=0.4)
