import asyncio
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime
import logging


@dataclass
class ExecutionResult:
    success: bool
    order_id: Optional[str]
    executed_price: Optional[float]
    executed_quantity: Optional[float]
    error: Optional[str]
    timestamp: float


class ExecutionEngine:
    """Execution engine for order management."""
    
    def __init__(self, config: Dict[str, Any]):
        self.mode = config.get("mode", "VERIFIED_TEST")
        self.logger = logging.getLogger(__name__)
        self.order_history = []
        self.pending_orders = {}
        self.execution_queue = asyncio.Queue()
        self._running = False
        self._worker_task = None
    
    async def execute_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: Optional[float] = None,
        order_type: str = "market"
    ) -> ExecutionResult:
        """Execute an order."""
        
        timestamp = datetime.now().timestamp()
        
        if self.mode == "VERIFIED_TEST":
            return await self._simulate_execution(
                symbol, side, quantity, price, order_type, timestamp
            )
        else:
            return await self._live_execution(
                symbol, side, quantity, price, order_type, timestamp
            )
    
    async def _simulate_execution(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: Optional[float],
        order_type: str,
        timestamp: float
    ) -> ExecutionResult:
        """Simulate order execution (VERIFIED_TEST mode)."""
        
        import random
        
        # Simulate slippage
        slippage = random.uniform(0.0001, 0.001)
        
        if price is None:
            # Get simulated current price
            base_prices = {
                "BTC/USD": 43500.0, "ETH/USD": 2250.0,
                "XAU/USD": 2020.0, "EUR/USD": 1.0850,
                "AAPL": 178.50, "SPY": 445.20
            }
            price = base_prices.get(symbol, 100.0)
        
        # Apply slippage
        if side == "buy":
            executed_price = price * (1 + slippage)
        else:
            executed_price = price * (1 - slippage)
        
        # Generate order ID
        order_id = f"SIM_{symbol}_{side}_{int(timestamp * 1000)}"
        
        result = ExecutionResult(
            success=True,
            order_id=order_id,
            executed_price=executed_price,
            executed_quantity=quantity,
            error=None,
            timestamp=timestamp
        )
        
        self.order_history.append(result)
        self.logger.info(f"Simulated execution: {order_id}")
        
        return result
    
    async def _live_execution(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: Optional[float],
        order_type: str,
        timestamp: float
    ) -> ExecutionResult:
        """Live order execution (LIVE mode)."""
        
        # This would connect to actual broker/exchange APIs
        # For now, return a simulated result
        
        error = "Live execution not implemented"
        
        result = ExecutionResult(
            success=False,
            order_id=None,
            executed_price=None,
            executed_quantity=None,
            error=error,
            timestamp=timestamp
        )
        
        self.logger.error(f"Live execution failed: {error}")
        
        return result
    
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel a pending order."""
        
        if order_id in self.pending_orders:
            del self.pending_orders[order_id]
            self.logger.info(f"Cancelled order: {order_id}")
            return True
        
        return False
    
    def get_order_history(self, limit: int = 100) -> List[ExecutionResult]:
        """Get order history."""
        return self.order_history[-limit:]
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """Get execution statistics."""
        
        if not self.order_history:
            return {
                "total_orders": 0,
                "successful_orders": 0,
                "failed_orders": 0,
                "success_rate": 0.0
            }
        
        successful = [o for o in self.order_history if o.success]
        failed = [o for o in self.order_history if not o.success]
        
        return {
            "total_orders": len(self.order_history),
            "successful_orders": len(successful),
            "failed_orders": len(failed),
            "success_rate": len(successful) / len(self.order_history) if self.order_history else 0.0
        }
    
    async def start(self) -> None:
        """Start execution engine."""
        self._running = True
        self._worker_task = asyncio.create_task(self._process_queue())
        self.logger.info("Execution engine started")
    
    async def stop(self) -> None:
        """Stop execution engine."""
        self._running = False
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        self.logger.info("Execution engine stopped")
    
    async def _process_queue(self) -> None:
        """Process execution queue."""
        while self._running:
            try:
                order = await asyncio.wait_for(
                    self.execution_queue.get(),
                    timeout=1.0
                )
                
                # Process order
                await self.execute_order(**order)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"Error processing queue: {e}")
    
    async def queue_order(self, order: Dict[str, Any]) -> None:
        """Queue an order for execution."""
        await self.execution_queue.put(order)