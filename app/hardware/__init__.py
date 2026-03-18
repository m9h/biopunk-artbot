"""Hardware abstraction layer for all output/input devices."""

from abc import ABC, abstractmethod
from typing import Optional


class OutputDevice(ABC):
    """Base interface for all hardware devices."""

    @abstractmethod
    def status(self) -> dict:
        """Return device status dict with at least a 'state' key."""
        ...

    @abstractmethod
    def execute(self, job) -> None:
        """Execute a job on this device."""
        ...

    @abstractmethod
    def cancel(self) -> None:
        """Cancel the current operation."""
        ...

    def camera_frame(self) -> Optional[bytes]:
        """Return a JPEG frame from the device's camera, or None."""
        return None
