from enum import Enum
from typing import List, Optional, Dict
from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings


class Mode(str, Enum):
    VERIFIED_TEST = "VERIFIED_TEST"
    LIVE = "LIVE"


class ConnectorConfig(BaseModel):
    alpaca_api_key: Optional[str] = Field(None, env="ALPACA_API_KEY")
    alpaca_secret_key: Optional[str] = Field(None, env="ALPACA_SECRET_KEY")
    alpaca_base_url: str = "https://paper-api.alpaca.markets"
    polygon_api_key: Optional[str] = Field(None, env="POLYGON_API_KEY")
    tradingview_username: Optional[str] = Field(None, env="TRADINGVIEW_USERNAME")
    tradingview_password: Optional[str] = Field(None, env="TRADINGVIEW_PASSWORD")
    metals_api_key: Optional[str] = Field(None, env="METALS_API_KEY")
    crypto_exchanges: List[str] = Field(default_factory=lambda: ["kraken", "coinbase", "bybit"])
    
    @validator('crypto_exchanges')
    def no_binance(cls, v):
        if 'binance' in [x.lower() for x in v]:
            raise ValueError("Binance is not allowed")
        return v


class RiskConfig(BaseModel):
    capital: float = Field(10000.0, env="CAPITAL", gt=0)
    risk_per_trade: float = Field(0.02, env="RISK_PER_TRADE", gt=0, le=0.05)
    max_portfolio_exposure: float = Field(0.3, gt=0, le=1.0)
    max_daily_loss: float = Field(0.05, gt=0, le=0.2)
    max_weekly_loss: float = Field(0.10, gt=0, le=0.3)
    max_consecutive_losses: int = Field(3, ge=1, le=10)
    min_risk_reward: float = Field(1.5, ge=1.0, le=5.0)
    volatility_adjusted_sl: bool = True
    atr_multiplier_sl: float = Field(1.5, ge=1.0, le=3.0)
    atr_multiplier_tp: float = Field(2.0, ge=1.0, le=5.0)
    max_spread: float = Field(0.001, gt=0, le=0.01)
    slippage_tolerance: float = Field(0.0005, gt=0, le=0.005)
    asset_class_exposure_caps: Dict[str, float] = Field(
        default_factory=lambda: {
            "crypto": 0.3,
            "forex": 0.3,
            "metals": 0.2,
            "indices": 0.1,
            "equities": 0.1
        }
    )


class TradingConfig(BaseModel):
    mode: Mode = Field(Mode.VERIFIED_TEST, env="MODE")
    symbols: List[str] = Field(
        default_factory=lambda: [
            "BTC/USD", "ETH/USD", "XAU/USD", "EUR/USD", 
            "GBP/USD", "AAPL", "SPY"
        ]
    )
    timeframes: List[str] = Field(default_factory=lambda: ["1h", "4h", "1d"])
    strategy_agreement_threshold: float = Field(0.6, ge=0.1, le=1.0)
    min_confidence: float = Field(0.3, ge=0.0, le=1.0)
    enable_telegram: bool = Field(True, env="ENABLE_TELEGRAM")
    telegram_bot_token: Optional[str] = Field(None, env="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: Optional[str] = Field(None, env="TELEGRAM_CHAT_ID")
    enable_ensemble: bool = True
    enable_regime_detection: bool = True
    enable_multi_timeframe: bool = True


class Config(BaseSettings):
    connectors: ConnectorConfig = Field(default_factory=ConnectorConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    trading: TradingConfig = Field(default_factory=TradingConfig)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False