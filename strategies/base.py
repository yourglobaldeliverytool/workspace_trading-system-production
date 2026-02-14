from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum
import numpy as np


class Signal(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass
class SignalOutput:
    signal: Signal
    confidence: float  # 0-1
    reason: str
    metadata: Dict[str, Any]


class BaseStrategy(ABC):
    """Base strategy class enforcing all required functionality."""
    
    def __init__(self, name: str, params: Dict[str, Any]):
        self.name = name
        self.params = params
        self.enabled = True
    
    @abstractmethod
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        """
        Generate trading signal based on data.
        
        Args:
            data: Dictionary containing OHLCV data and indicators
            symbol: Trading symbol
        
        Returns:
            SignalOutput or None if no signal
        """
        pass
    
    def enable(self) -> None:
        self.enabled = True
    
    def disable(self) -> None:
        self.enabled = False
    
    def is_enabled(self) -> bool:
        return self.enabled