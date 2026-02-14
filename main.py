#!/usr/bin/env python3
"""
Institutional-Grade Trading Intelligence & Execution System
Main Application Entry Point
"""

import asyncio
import sys
import signal
from pathlib import Path
from datetime import datetime
import logging

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config import load_config
from config.config import Mode
from connectors import *
from strategies import BaseStrategy, Signal
from registry import StrategyRegistry
from risk import RiskEngine
from ensemble import AIEnsembleLayer, MarketRegimeDetection
from execution import ExecutionEngine
from data_validation import DataValidator
from notifications import TradingLogger, TelegramNotifier
from utils import resample_data, calculate_returns, format_timestamp


class TradingSystem:
    """Main trading system orchestrator."""
    
    def __init__(self):
        self.config = None
        self.logger = None
        self.telegram = None
        self.connectors = {}
        self.strategy_registry = None
        self.risk_engine = None
        self.ensemble = None
        self.regime_detection = None
        self.execution_engine = None
        self.data_validator = None
        self._running = False
        self._shutdown_event = asyncio.Event()
    
    async def initialize(self) -> bool:
        """Initialize all system components."""
        try:
            # Load configuration
            self.config = load_config()
            
            # Initialize logger
            self.logger = TradingLogger(
                name="trading_system",
                log_dir="logs",
                level="INFO"
            )
            self.logger.system("system", "Initializing trading system")
            
            # Log mode
            mode = self.config.trading.mode.value
            self.logger.info(f"Running in {mode} mode")
            
            # Initialize Telegram if enabled
            if self.config.trading.enable_telegram:
                self.telegram = TelegramNotifier(
                    bot_token=self.config.trading.telegram_bot_token,
                    chat_id=self.config.trading.telegram_chat_id
                )
                await self.telegram.initialize()
                if self.telegram.enabled:
                    await self.telegram.notify_system(
                        "System Start",
                        f"Trading system initialized in {mode} mode"
                    )
            
            # Initialize connectors
            await self._initialize_connectors()
            
            # Initialize strategy registry
            self.strategy_registry = StrategyRegistry()
            self.strategy_registry.auto_load_strategies()
            
            # Validate strategies
            registry_status = self.strategy_registry.validate_registry()
            self.logger.info(f"Strategy registry: {registry_status}")
            
            if registry_status["issues"]:
                for issue in registry_status["issues"]:
                    self.logger.warning(f"Registry issue: {issue}")
            
            # Initialize risk engine
            risk_config = {
                "capital": self.config.risk.capital,
                "risk_per_trade": self.config.risk.risk_per_trade,
                "max_portfolio_exposure": self.config.risk.max_portfolio_exposure,
                "max_daily_loss": self.config.risk.max_daily_loss,
                "max_weekly_loss": self.config.risk.max_weekly_loss,
                "max_consecutive_losses": self.config.risk.max_consecutive_losses,
                "min_risk_reward": self.config.risk.min_risk_reward,
                "volatility_adjusted_sl": self.config.risk.volatility_adjusted_sl,
                "atr_multiplier_sl": self.config.risk.atr_multiplier_sl,
                "atr_multiplier_tp": self.config.risk.atr_multiplier_tp,
                "max_spread": self.config.risk.max_spread,
                "slippage_tolerance": self.config.risk.slippage_tolerance,
                "asset_class_exposure_caps": self.config.risk.asset_class_exposure_caps
            }
            self.risk_engine = RiskEngine(risk_config)
            
            # Initialize ensemble layer
            if self.config.trading.enable_ensemble:
                ensemble_config = {
                    "strategy_agreement_threshold": self.config.trading.strategy_agreement_threshold,
                    "min_confidence": self.config.trading.min_confidence
                }
                self.ensemble = AIEnsembleLayer(ensemble_config)
            
            # Initialize regime detection
            if self.config.trading.enable_regime_detection:
                self.regime_detection = MarketRegimeDetection()
            
            # Initialize execution engine
            execution_config = {
                "mode": mode
            }
            self.execution_engine = ExecutionEngine(execution_config)
            await self.execution_engine.start()
            
            # Initialize data validator
            self.data_validator = DataValidator()
            
            self.logger.system("system", "All components initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Initialization failed: {e}")
            if self.telegram and self.telegram.enabled:
                await self.telegram.notify_risk(
                    "Initialization Error",
                    str(e),
                    "CRITICAL"
                )
            return False
    
    async def _initialize_connectors(self) -> None:
        """Initialize all data connectors."""
        connector_configs = {
            "alpaca_api_key": self.config.connectors.alpaca_api_key,
            "alpaca_secret_key": self.config.connectors.alpaca_secret_key,
            "alpaca_base_url": self.config.connectors.alpaca_base_url,
            "polygon_api_key": self.config.connectors.polygon_api_key,
            "tradingview_username": self.config.connectors.tradingview_username,
            "tradingview_password": self.config.connectors.tradingview_password,
            "metals_api_key": self.config.connectors.metals_api_key,
            "crypto_exchanges": self.config.connectors.crypto_exchanges
        }
        
        # Initialize connectors
        connectors_to_init = [
            ("alpaca", AlpacaConnector),
            ("polygon", PolygonConnector),
            ("forex", ForexConnector),
            ("crypto", CryptoConnector),
            ("metals", MetalsConnector),
            ("indices", IndexDataConnector)
        ]
        
        for name, connector_class in connectors_to_init:
            try:
                connector = connector_class(connector_configs)
                await connector.connect()
                
                if connector.is_enabled():
                    self.connectors[name] = connector
                    self.logger.info(f"Connector '{name}' initialized (health: {connector.health_score():.1f})")
                else:
                    self.logger.warning(f"Connector '{name}' disabled - missing credentials")
                    
            except Exception as e:
                self.logger.warning(f"Connector '{name}' initialization failed: {e}")
    
    async def run(self) -> None:
        """Main trading loop."""
        if not self._running:
            return
        
        self.logger.info("Starting main trading loop")
        
        try:
            while self._running and not self._shutdown_event.is_set():
                # Process each symbol
                for symbol in self.config.trading.symbols:
                    try:
                        await self._process_symbol(symbol)
                    except Exception as e:
                        self.logger.error(f"Error processing {symbol}: {e}")
                
                # Wait before next iteration
                await asyncio.sleep(60)
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            self.logger.error(f"Trading loop error: {e}")
    
    async def _process_symbol(self, symbol: str) -> None:
        """Process a single trading symbol."""
        # Get OHLCV data
        ohlcv = await self._fetch_ohlcv(symbol)
        if not ohlcv:
            return
        
        # Convert to numpy arrays
        import numpy as np
        
        data = {
            "close": np.array([c["close"] for c in ohlcv]),
            "open": np.array([c["open"] for c in ohlcv]),
            "high": np.array([c["high"] for c in ohlcv]),
            "low": np.array([c["low"] for c in ohlcv]),
            "volume": np.array([c["volume"] for c in ohlcv])
        }
        
        # Detect market regime
        if self.regime_detection:
            regime = self.regime_detection.detect_regime(data)
            self.logger.debug(f"Regime for {symbol}: {regime.trend.value}")
        
        # Generate signals from all strategies
        signals = []
        for strategy_name, strategy_instance in self.strategy_registry.get_all_instances().items():
            if not strategy_instance.is_enabled():
                continue
            
            try:
                signal = strategy_instance.generate_signal(data, symbol)
                if signal and signal.signal != Signal.HOLD:
                    signals.append(signal)
            except Exception as e:
                self.logger.debug(f"Strategy {strategy_name} error: {e}")
        
        # Aggregate signals through ensemble
        if signals and self.ensemble:
            ensemble_signal = self.ensemble.aggregate_signals(signals, symbol)
            
            if ensemble_signal and ensemble_signal.signal != Signal.HOLD:
                await self._handle_ensemble_signal(symbol, ensemble_signal, data)
    
    async def _fetch_ohlcv(self, symbol: str) -> list:
        """Fetch OHLCV data for symbol."""
        # Determine which connector to use
        connector = self._get_connector_for_symbol(symbol)
        if not connector:
            return []
        
        try:
            timeframe = self.config.trading.timeframes[0]
            ohlcv = await connector.get_ohlcv(symbol, timeframe, limit=100)
            
            if ohlcv:
                # Validate data
                validation = self.data_validator.validate_ohlcv(symbol, ohlcv, connector.name)
                
                if not validation.is_valid:
                    self.logger.warning(
                        f"Data validation failed for {symbol}: {validation.issues}"
                    )
                    return []
            
            return ohlcv or []
            
        except Exception as e:
            self.logger.error(f"Failed to fetch OHLCV for {symbol}: {e}")
            return []
    
    def _get_connector_for_symbol(self, symbol: str):
        """Get appropriate connector for symbol."""
        if "/" in symbol:
            if any(s in symbol for s in ["BTC", "ETH", "SOL"]):
                return self.connectors.get("crypto")
            elif "XAU" in symbol or "XAG" in symbol:
                return self.connectors.get("metals")
            else:
                return self.connectors.get("forex")
        elif symbol in ["SPX", "NDX", "DJI", "VIX"]:
            return self.connectors.get("indices")
        else:
            return self.connectors.get("alpaca")
    
    async def _handle_ensemble_signal(
        self,
        symbol: str,
        ensemble_signal,
        data
    ) -> None:
        """Handle ensemble trading signal."""
        signal = ensemble_signal.signal.value
        
        self.logger.signal({
            "symbol": symbol,
            "signal": signal,
            "confidence": ensemble_signal.confidence,
            "strategies": ensemble_signal.participating_strategies
        })
        
        # Notify Telegram
        if self.telegram and self.telegram.enabled:
            await self.telegram.notify_signal(
                symbol,
                signal,
                ensemble_signal.confidence,
                f"Ensemble: {len(ensemble_signal.participating_strategies)} strategies"
            )
        
        # In LIVE mode, execute trades
        if self.config.trading.mode.value == "LIVE":
            await self._execute_trade(symbol, ensemble_signal, data)
    
    async def _execute_trade(
        self,
        symbol: str,
        ensemble_signal,
        data
    ) -> None:
        """Execute trade based on ensemble signal."""
        import numpy as np
        
        # Get current price
        connector = self._get_connector_for_symbol(symbol)
        if not connector:
            return
        
        current_price = await connector.get_price(symbol)
        if not current_price:
            return
        
        # Calculate ATR for dynamic SL/TP
        from indicators import ATR
        atr_value = ATR(data["high"], data["low"], data["close"], 14)[-1]
        if np.isnan(atr_value):
            atr_value = current_price * 0.01
        
        # Calculate position size using risk engine
        risk_metrics = self.risk_engine.calculate_position_size(
            current_price,
            current_price * 0.99,  # Placeholder SL
            symbol,
            atr_value
        )
        
        # Calculate actual SL/TP based on ATR
        if ensemble_signal.signal.value == "BUY":
            stop_loss = current_price - (atr_value * self.config.risk.atr_multiplier_sl)
            take_profit = current_price + (atr_value * self.config.risk.atr_multiplier_tp)
        else:
            stop_loss = current_price + (atr_value * self.config.risk.atr_multiplier_sl)
            take_profit = current_price - (atr_value * self.config.risk.atr_multiplier_tp)
        
        # Validate trade
        is_valid, reason = self.risk_engine.validate_trade(
            symbol,
            current_price,
            risk_metrics.max_position_size,
            stop_loss,
            atr=atr_value
        )
        
        if not is_valid:
            self.logger.warning(f"Trade validation failed for {symbol}: {reason}")
            return
        
        # Execute order
        side = ensemble_signal.signal.value.lower()
        result = await self.execution_engine.execute_order(
            symbol,
            side,
            risk_metrics.max_position_size,
            current_price,
            "market"
        )
        
        if result.success:
            self.logger.trade({
                "symbol": symbol,
                "side": side,
                "quantity": result.executed_quantity,
                "price": result.executed_price,
                "order_id": result.order_id
            })
            
            # Notify Telegram
            if self.telegram and self.telegram.enabled:
                await self.telegram.notify_trade(
                    symbol,
                    side,
                    result.executed_quantity,
                    result.executed_price
                )
            
            # Update risk engine
            self.risk_engine.update_after_trade(
                symbol,
                0.0,  # PnL will be calculated later
                risk_metrics.max_position_size,
                current_price
            )
        else:
            self.logger.error(f"Order execution failed: {result.error}")
    
    async def start(self) -> None:
        """Start the trading system."""
        self._running = True
        self.logger.system("system", "Trading system started")
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # Run main loop
        await self.run()
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        self.logger.info(f"Received signal {signum}, initiating shutdown...")
        self._shutdown_event.set()
    
    async def shutdown(self) -> None:
        """Gracefully shutdown the trading system."""
        self.logger.system("system", "Initiating graceful shutdown...")
        self._running = False
        self._shutdown_event.set()
        
        # Stop execution engine
        if self.execution_engine:
            await self.execution_engine.stop()
        
        # Disconnect connectors
        for connector in self.connectors.values():
            await connector.disconnect()
        
        # Save ensemble weights
        if self.ensemble:
            try:
                self.ensemble.persist_weights("data/ensemble_weights.json")
            except Exception as e:
                self.logger.error(f"Failed to persist ensemble weights: {e}")
        
        self.logger.system("system", "Trading system shutdown complete")
        
        # Notify Telegram
        if self.telegram and self.telegram.enabled:
            await self.telegram.notify_system(
                "System Shutdown",
                "Trading system shut down gracefully"
            )


def health_check() -> dict:
    """Health check endpoint."""
    import os
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "mode": os.getenv("MODE", "VERIFIED_TEST")
    }


async def main():
    """Main entry point."""
    import os
    
    system = TradingSystem()
    
    if not await system.initialize():
        print("Failed to initialize trading system")
        sys.exit(1)
    
    try:
        await system.start()
    except KeyboardInterrupt:
        print("\nShutdown requested...")
    finally:
        await system.shutdown()


if __name__ == "__main__":
    asyncio.run(main())