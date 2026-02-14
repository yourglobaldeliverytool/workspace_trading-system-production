import numpy as np
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime, timedelta
import asyncio


@dataclass
class RiskMetrics:
    max_position_size: float
    stop_loss: float
    take_profit: float
    risk_reward_ratio: float
    position_concentration: float


@dataclass
class CircuitBreakerState:
    is_triggered: bool
    triggered_at: Optional[datetime]
    reason: str
    cooldown_remaining: float


class RiskEngine:
    """Institutional-grade risk management engine."""
    
    def __init__(self, config: Dict[str, Any]):
        self.capital = config.get("capital", 10000.0)
        self.risk_per_trade = config.get("risk_per_trade", 0.02)
        self.max_portfolio_exposure = config.get("max_portfolio_exposure", 0.3)
        self.max_daily_loss = config.get("max_daily_loss", 0.05)
        self.max_weekly_loss = config.get("max_weekly_loss", 0.10)
        self.max_consecutive_losses = config.get("max_consecutive_losses", 3)
        self.min_risk_reward = config.get("min_risk_reward", 1.5)
        self.volatility_adjusted_sl = config.get("volatility_adjusted_sl", True)
        self.atr_multiplier_sl = config.get("atr_multiplier_sl", 1.5)
        self.atr_multiplier_tp = config.get("atr_multiplier_tp", 2.0)
        self.max_spread = config.get("max_spread", 0.001)
        self.slippage_tolerance = config.get("slippage_tolerance", 0.0005)
        self.asset_class_exposure_caps = config.get("asset_class_exposure_caps", {})
        
        self.current_exposure = 0.0
        self.daily_pnl = 0.0
        self.weekly_pnl = 0.0
        self.consecutive_losses = 0
        self.last_trade_time = None
        self.daily_trades = []
        self.connector_circuit_breakers = {}
        self.global_circuit_breaker = CircuitBreakerState(
            is_triggered=False,
            triggered_at=None,
            reason="",
            cooldown_remaining=0.0
        )
        self.asset_class_exposure = {}
    
    def calculate_position_size(
        self,
        entry_price: float,
        stop_loss: float,
        symbol: str,
        atr: Optional[float] = None
    ) -> RiskMetrics:
        """Calculate position size based on risk parameters."""
        # Calculate stop loss distance
        sl_distance = abs(entry_price - stop_loss) / entry_price
        
        # Adjust for volatility
        if self.volatility_adjusted_sl and atr is not None:
            atr_percent = atr / entry_price
            sl_distance = max(sl_distance, atr_percent * self.atr_multiplier_sl)
        
        # Calculate position size
        risk_amount = self.capital * self.risk_per_trade
        position_size = risk_amount / (entry_price * sl_distance)
        
        # Check max portfolio exposure
        max_position_value = self.capital * self.max_portfolio_exposure
        position_value = position_size * entry_price
        
        if position_value > max_position_value:
            position_size = max_position_value / entry_price
        
        # Calculate take profit
        tp_distance = sl_distance * self.atr_multiplier_tp
        if stop_loss > entry_price:
            take_profit = entry_price * (1 - tp_distance)
        else:
            take_profit = entry_price * (1 + tp_distance)
        
        # Calculate risk/reward
        risk_reward = tp_distance / sl_distance
        
        # Check minimum risk/reward
        if risk_reward < self.min_risk_reward:
            position_size = 0
        
        # Check position concentration
        position_concentration = (position_size * entry_price) / self.capital
        
        return RiskMetrics(
            max_position_size=position_size,
            stop_loss=stop_loss,
            take_profit=take_profit,
            risk_reward_ratio=risk_reward,
            position_concentration=position_concentration
        )
    
    def validate_trade(
        self,
        symbol: str,
        entry_price: float,
        position_size: float,
        stop_loss: float,
        spread: float = 0.0,
        atr: Optional[float] = None
    ) -> tuple[bool, str]:
        """Validate trade against all risk constraints."""
        
        # Check global circuit breaker
        if self.global_circuit_breaker.is_triggered:
            cooldown = self._check_circuit_breaker_cooldown()
            if cooldown > 0:
                return False, f"Global circuit breaker active. Cooldown: {cooldown:.1f}s"
        
        # Check daily loss limit
        daily_loss_pct = abs(min(0, self.daily_pnl)) / self.capital
        if daily_loss_pct >= self.max_daily_loss:
            self._trigger_global_circuit_breaker("Daily loss limit reached")
            return False, f"Daily loss limit reached: {daily_loss_pct:.2%}"
        
        # Check weekly loss limit
        weekly_loss_pct = abs(min(0, self.weekly_pnl)) / self.capital
        if weekly_loss_pct >= self.max_weekly_loss:
            self._trigger_global_circuit_breaker("Weekly loss limit reached")
            return False, f"Weekly loss limit reached: {weekly_loss_pct:.2%}"
        
        # Check consecutive losses
        if self.consecutive_losses >= self.max_consecutive_losses:
            return False, f"Max consecutive losses reached: {self.consecutive_losses}"
        
        # Check spread
        spread_pct = spread / entry_price
        if spread_pct > self.max_spread:
            return False, f"Spread too high: {spread_pct:.4f} > {self.max_spread:.4f}"
        
        # Check position size
        position_value = position_size * entry_price
        exposure_pct = position_value / self.capital
        
        if exposure_pct > self.max_portfolio_exposure:
            return False, f"Position exceeds max exposure: {exposure_pct:.2%} > {self.max_portfolio_exposure:.2%}"
        
        # Check risk/reward
        sl_distance = abs(entry_price - stop_loss) / entry_price
        if self.volatility_adjusted_sl and atr is not None:
            atr_percent = atr / entry_price
            if sl_distance < atr_percent * 0.5:
                return False, f"Stop loss too tight: {sl_distance:.4f} < {atr_percent * 0.5:.4f}"
        
        # Check asset class exposure
        asset_class = self._get_asset_class(symbol)
        if asset_class:
            current_asset_exposure = self.asset_class_exposure.get(asset_class, 0.0)
            max_asset_exposure = self.asset_class_exposure_caps.get(asset_class, 1.0)
            
            new_asset_exposure = current_asset_exposure + exposure_pct
            if new_asset_exposure > max_asset_exposure:
                return False, f"{asset_class} exposure cap: {new_asset_exposure:.2%} > {max_asset_exposure:.2%}"
        
        # Check connector circuit breaker
        if symbol in self.connector_circuit_breakers:
            cb_state = self.connector_circuit_breakers[symbol]
            if cb_state.is_triggered:
                return False, f"Connector circuit breaker active for {symbol}"
        
        return True, "Trade validated"
    
    def update_after_trade(
        self,
        symbol: str,
        pnl: float,
        position_size: float,
        entry_price: float
    ) -> None:
        """Update risk metrics after trade."""
        self.current_exposure += (position_size * entry_price)
        self.daily_pnl += pnl
        self.weekly_pnl += pnl
        self.last_trade_time = datetime.now()
        
        # Track consecutive losses
        if pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0
        
        # Update asset class exposure
        asset_class = self._get_asset_class(symbol)
        if asset_class:
            exposure_pct = (position_size * entry_price) / self.capital
            self.asset_class_exposure[asset_class] = self.asset_class_exposure.get(asset_class, 0.0) + exposure_pct
        
        # Record trade
        self.daily_trades.append({
            "symbol": symbol,
            "pnl": pnl,
            "time": datetime.now(),
            "position_size": position_size
        })
    
    def trigger_connector_circuit_breaker(
        self,
        connector_name: str,
        reason: str,
        cooldown: float = 300.0
    ) -> None:
        """Trigger circuit breaker for a specific connector."""
        self.connector_circuit_breakers[connector_name] = CircuitBreakerState(
            is_triggered=True,
            triggered_at=datetime.now(),
            reason=reason,
            cooldown_remaining=cooldown
        )
    
    def reset_daily_metrics(self) -> None:
        """Reset daily risk metrics."""
        self.daily_pnl = 0.0
        self.daily_trades = []
        self.current_exposure = 0.0
        self.asset_class_exposure = {}
    
    def reset_weekly_metrics(self) -> None:
        """Reset weekly risk metrics."""
        self.weekly_pnl = 0.0
    
    def get_risk_summary(self) -> Dict[str, Any]:
        """Get current risk summary."""
        return {
            "capital": self.capital,
            "daily_pnl": self.daily_pnl,
            "daily_pnl_pct": self.daily_pnl / self.capital,
            "weekly_pnl": self.weekly_pnl,
            "weekly_pnl_pct": self.weekly_pnl / self.capital,
            "current_exposure": self.current_exposure,
            "exposure_pct": self.current_exposure / self.capital,
            "consecutive_losses": self.consecutive_losses,
            "global_circuit_breaker": self.global_circuit_breaker.is_triggered,
            "asset_class_exposure": self.asset_class_exposure
        }
    
    def _trigger_global_circuit_breaker(self, reason: str) -> None:
        """Trigger global circuit breaker."""
        self.global_circuit_breaker = CircuitBreakerState(
            is_triggered=True,
            triggered_at=datetime.now(),
            reason=reason,
            cooldown_remaining=3600.0  # 1 hour cooldown
        )
    
    def _check_circuit_breaker_cooldown(self) -> float:
        """Check if circuit breaker cooldown has expired."""
        if not self.global_circuit_breaker.is_triggered:
            return 0.0
        
        if self.global_circuit_breaker.triggered_at:
            elapsed = (datetime.now() - self.global_circuit_breaker.triggered_at).total_seconds()
            cooldown = self.global_circuit_breaker.cooldown_remaining - elapsed
            
            if cooldown <= 0:
                self.global_circuit_breaker.is_triggered = False
                return 0.0
            
            return cooldown
        
        return 0.0
    
    def _get_asset_class(self, symbol: str) -> Optional[str]:
        """Determine asset class from symbol."""
        symbol_upper = symbol.upper()
        
        if "/" in symbol_upper:  # Forex or Crypto
            if symbol_upper.startswith(("BTC", "ETH", "SOL", "XRP")):
                return "crypto"
            elif symbol_upper in ("XAU/USD", "XAG/USD", "GOLD", "SILVER"):
                return "metals"
            else:
                return "forex"
        elif symbol_upper in ("SPX", "NDX", "DJI", "VIX", "SPY", "QQQ"):
            return "indices"
        else:
            return "equities"
    
    def check_abnormal_volatility(
        self,
        current_volatility: float,
        historical_volatility: float,
        threshold: float = 2.0
    ) -> bool:
        """Check for abnormal volatility."""
        if historical_volatility == 0:
            return False
        
        ratio = current_volatility / historical_volatility
        return ratio > threshold