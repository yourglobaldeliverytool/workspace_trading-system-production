import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime


class TelegramNotifier:
    """Telegram notification system."""
    
    def __init__(self, bot_token: Optional[str] = None, chat_id: Optional[str] = None):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.enabled = bool(bot_token and chat_id)
        self.logger = logging.getLogger(__name__)
        self._bot = None
        self._initialized = False
    
    async def initialize(self) -> bool:
        """Initialize Telegram bot."""
        if not self.enabled:
            self.logger.info("Telegram notifications disabled - missing credentials")
            return False
        
        try:
            from telegram import Bot
            self._bot = Bot(token=self.bot_token)
            
            # Test connection
            await self._bot.get_me()
            self._initialized = True
            self.logger.info("Telegram bot initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Telegram bot: {e}")
            self.enabled = False
            return False
    
    async def send_message(self, message: str) -> bool:
        """Send message to Telegram."""
        if not self.enabled or not self._initialized:
            return False
        
        try:
            await self._bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode="Markdown"
            )
            return True
        except Exception as e:
            self.logger.error(f"Failed to send Telegram message: {e}")
            return False
    
    async def notify_trade(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        pnl: Optional[float] = None
    ) -> None:
        """Notify about trade execution."""
        message = f"""
📊 *Trade Executed*

• Symbol: `{symbol}`
• Side: `{side.upper()}`
• Quantity: `{quantity:.4f}`
• Price: `${price:.2f}`
"""
        
        if pnl is not None:
            emoji = "✅" if pnl >= 0 else "❌"
            message += f"• PnL: `{emoji} ${pnl:.2f}`"
        
        await self.send_message(message)
    
    async def notify_signal(
        self,
        symbol: str,
        signal: str,
        confidence: float,
        reason: str
    ) -> None:
        """Notify about trading signal."""
        emoji_map = {
            "BUY": "🟢",
            "SELL": "🔴",
            "HOLD": "⏸️"
        }
        
        message = f"""
{emoji_map.get(signal, '⏸️')} *Trading Signal*

• Symbol: `{symbol}`
• Signal: `{signal}`
• Confidence: `{confidence:.2%}`
• Reason: `{reason}`
"""
        
        await self.send_message(message)
    
    async def notify_risk(
        self,
        event_type: str,
        message: str,
        severity: str = "WARNING"
    ) -> None:
        """Notify about risk events."""
        emoji_map = {
            "INFO": "ℹ️",
            "WARNING": "⚠️",
            "ERROR": "🚨",
            "CRITICAL": "🔴"
        }
        
        emoji = emoji_map.get(severity, "⚠️")
        
        message = f"""
{emoji} *Risk Alert*

• Type: `{event_type}`
• Severity: `{severity}`
• Message: `{message}`
• Time: `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`
"""
        
        await self.send_message(message)
    
    async def notify_system(
        self,
        event: str,
        message: str
    ) -> None:
        """Notify about system events."""
        message = f"""
🔧 *System Event*

• Event: `{event}`
• Message: `{message}`
• Time: `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`
"""
        
        await self.send_message(message)
    
    async def notify_daily_summary(
        self,
        trades: int,
        pnl: float,
        win_rate: float
    ) -> None:
        """Send daily trading summary."""
        emoji = "✅" if pnl >= 0 else "❌"
        
        message = f"""
📅 *Daily Trading Summary*

• Date: `{datetime.now().strftime('%Y-%m-%d')}`
• Total Trades: `{trades}`
• Daily PnL: `{emoji} ${pnl:.2f}`
• Win Rate: `{win_rate:.2%}`
"""
        
        await self.send_message(message)