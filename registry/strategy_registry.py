import importlib
import inspect
from typing import Dict, List, Type, Any
from strategies.base import BaseStrategy


class StrategyRegistry:
    """Registry for managing and auto-loading trading strategies."""
    
    def __init__(self):
        self._strategies: Dict[str, Type[BaseStrategy]] = {}
        self._instances: Dict[str, BaseStrategy] = {}
        self._initialized = False
    
    def register(self, strategy_class: Type[BaseStrategy]) -> None:
        """Register a strategy class."""
        if not issubclass(strategy_class, BaseStrategy):
            raise ValueError(f"{strategy_class.__name__} must inherit from BaseStrategy")
        
        self._strategies[strategy_class.__name__] = strategy_class
    
    def auto_load_strategies(self) -> None:
        """Auto-load all strategies from the strategies module."""
        if self._initialized:
            return
        
        try:
            # Import all strategy modules
            from strategies import (
                trend_following, mean_reversion, breakout, 
                volatility, market_structure, multi_timeframe
            )
            
            modules = [
                trend_following, mean_reversion, breakout,
                volatility, market_structure, multi_timeframe
            ]
            
            # Register all strategy classes
            for module in modules:
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if (issubclass(obj, BaseStrategy) and 
                        obj is not BaseStrategy and
                        obj.__module__.startswith('strategies.')):
                        self.register(obj)
            
            self._initialized = True
            
        except Exception as e:
            raise RuntimeError(f"Failed to auto-load strategies: {e}")
    
    def get_strategy(self, name: str, params: Dict[str, Any] = None) -> BaseStrategy:
        """Get or create a strategy instance."""
        if name not in self._strategies:
            raise ValueError(f"Strategy '{name}' not found in registry")
        
        if name not in self._instances:
            strategy_class = self._strategies[name]
            params = params or {}
            self._instances[name] = strategy_class(**params)
        
        return self._instances[name]
    
    def get_all_strategies(self) -> Dict[str, Type[BaseStrategy]]:
        """Get all registered strategy classes."""
        return self._strategies.copy()
    
    def get_all_instances(self) -> Dict[str, BaseStrategy]:
        """Get all strategy instances."""
        return self._instances.copy()
    
    def is_registered(self, name: str) -> bool:
        """Check if a strategy is registered."""
        return name in self._strategies
    
    def get_enabled_strategies(self) -> List[str]:
        """Get list of enabled strategies."""
        return [
            name for name, instance in self._instances.items()
            if instance.is_enabled()
        ]
    
    def enable_strategy(self, name: str) -> None:
        """Enable a strategy."""
        if name in self._instances:
            self._instances[name].enable()
    
    def disable_strategy(self, name: str) -> None:
        """Disable a strategy."""
        if name in self._instances:
            self._instances[name].disable()
    
    def initialize_all(self, params: Dict[str, Any] = None) -> None:
        """Initialize all strategies with optional params."""
        params = params or {}
        
        for name, strategy_class in self._strategies.items():
            if name not in self._instances:
                strategy_params = params.get(name, {})
                self._instances[name] = strategy_class(**strategy_params)
    
    def validate_registry(self) -> Dict[str, Any]:
        """Validate the registry and return status."""
        status = {
            "total_strategies": len(self._strategies),
            "initialized_instances": len(self._instances),
            "enabled_strategies": len(self.get_enabled_strategies()),
            "strategy_names": list(self._strategies.keys()),
            "issues": []
        }
        
        # Check for empty registry
        if status["total_strategies"] == 0:
            status["issues"].append("No strategies registered")
        
        # Check for uninitialized strategies
        if status["initialized_instances"] == 0:
            status["issues"].append("No strategy instances initialized")
        
        # Verify all strategies inherit from BaseConnector (typo in original)
        for name, strategy_class in self._strategies.items():
            if not issubclass(strategy_class, BaseStrategy):
                status["issues"].append(f"{name} does not inherit from BaseStrategy")
        
        return status
    
    def clear_instances(self) -> None:
        """Clear all strategy instances."""
        self._instances.clear()