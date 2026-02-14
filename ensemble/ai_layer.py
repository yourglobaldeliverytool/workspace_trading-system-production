import numpy as np
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from strategies.base import SignalOutput, Signal
import json


@dataclass
class EnsembleSignal:
    signal: Signal
    confidence: float
    participating_strategies: List[str]
    strategy_weights: Dict[str, float]
    metadata: Dict[str, Any]


class AIEnsembleLayer:
    """AI ensemble layer for weighted signal voting and confidence scoring."""
    
    def __init__(self, config: Dict[str, Any]):
        self.agreement_threshold = config.get("strategy_agreement_threshold", 0.6)
        self.min_confidence = config.get("min_confidence", 0.3)
        self.strategy_weights = {}  # Dynamic weighting by performance
        self.strategy_performance = {}  # Track rolling performance
        self.max_history = 100
        
        # Initialize default weights
        self._initialize_default_weights()
    
    def aggregate_signals(
        self,
        signals: List[SignalOutput],
        symbol: str
    ) -> Optional[EnsembleSignal]:
        """Aggregate multiple strategy signals using weighted voting."""
        
        if not signals:
            return None
        
        # Separate buy and sell signals
        buy_signals = [s for s in signals if s.signal == Signal.BUY]
        sell_signals = [s for s in signals if s.signal == Signal.SELL]
        
        if not buy_signals and not sell_signals:
            return None
        
        # Calculate weighted scores
        buy_score = self._calculate_weighted_score(buy_signals, Signal.BUY)
        sell_score = self._calculate_weighted_score(sell_signals, Signal.SELL)
        
        # Determine final signal based on weighted scores
        if buy_score > sell_score and buy_score > self.agreement_threshold:
            return self._create_ensemble_signal(
                Signal.BUY, 
                buy_score, 
                buy_signals,
                symbol
            )
        
        if sell_score > buy_score and sell_score > self.agreement_threshold:
            return self._create_ensemble_signal(
                Signal.SELL, 
                sell_score, 
                sell_signals,
                symbol
            )
        
        return None
    
    def update_strategy_performance(
        self,
        strategy_name: str,
        success: bool,
        pnl: float
    ) -> None:
        """Update strategy performance for adaptive weighting."""
        
        if strategy_name not in self.strategy_performance:
            self.strategy_performance[strategy_name] = {
                "trades": 0,
                "wins": 0,
                "total_pnl": 0.0,
                "win_rate": 0.0,
                "avg_pnl": 0.0
            }
        
        perf = self.strategy_performance[strategy_name]
        perf["trades"] += 1
        perf["total_pnl"] += pnl
        
        if success:
            perf["wins"] += 1
        
        perf["win_rate"] = perf["wins"] / perf["trades"]
        perf["avg_pnl"] = perf["total_pnl"] / perf["trades"]
        
        # Update weight based on performance
        self._update_strategy_weight(strategy_name)
    
    def _calculate_weighted_score(
        self,
        signals: List[SignalOutput],
        signal_type: Signal
    ) -> float:
        """Calculate weighted score for a signal type."""
        if not signals:
            return 0.0
        
        total_weight = 0.0
        weighted_confidence = 0.0
        
        for signal in signals:
            weight = self.strategy_weights.get(signal.__class__.__name__, 1.0)
            total_weight += weight
            weighted_confidence += signal.confidence * weight
        
        if total_weight == 0:
            return 0.0
        
        # Calculate agreement factor
        agreement_factor = len(signals) / max(1, len(signals) + 1)
        
        avg_confidence = weighted_confidence / total_weight
        
        # Apply Bayesian confidence adjustment
        adjusted_confidence = self._bayesian_adjustment(
            avg_confidence, 
            len(signals)
        )
        
        return adjusted_confidence * agreement_factor
    
    def _bayesian_adjustment(
        self,
        confidence: float,
        num_strategies: int
    ) -> float:
        """Apply Bayesian confidence adjustment."""
        # More strategies = higher confidence (up to a point)
        prior_weight = 0.5
        evidence_weight = min(1.0, num_strategies / 10.0)
        
        adjusted = (confidence * evidence_weight) + (0.5 * prior_weight)
        return min(1.0, adjusted)
    
    def _create_ensemble_signal(
        self,
        signal: Signal,
        confidence: float,
        participating_signals: List[SignalOutput],
        symbol: str
    ) -> EnsembleSignal:
        """Create ensemble signal from participating strategies."""
        
        participating_names = [s.__class__.__name__ for s in participating_signals]
        strategy_weights = {
            name: self.strategy_weights.get(name, 1.0)
            for name in participating_names
        }
        
        # Performance decay logic
        decay_factor = self._calculate_performance_decay(participating_names)
        final_confidence = confidence * decay_factor
        
        return EnsembleSignal(
            signal=signal,
            confidence=final_confidence,
            participating_strategies=participating_names,
            strategy_weights=strategy_weights,
            metadata={
                "symbol": symbol,
                "decay_factor": decay_factor,
                "num_strategies": len(participating_names)
            }
        )
    
    def _calculate_performance_decay(
        self,
        strategy_names: List[str]
    ) -> float:
        """Calculate performance decay factor for participating strategies."""
        if not strategy_names:
            return 1.0
        
        win_rates = []
        for name in strategy_names:
            if name in self.strategy_performance:
                win_rates.append(self.strategy_performance[name]["win_rate"])
        
        if not win_rates:
            return 1.0
        
        avg_win_rate = np.mean(win_rates)
        
        # Decay factor based on average win rate
        # 50% win rate = 1.0 decay factor
        # Higher win rate = higher decay factor (up to 1.2)
        # Lower win rate = lower decay factor (down to 0.8)
        
        if avg_win_rate >= 0.5:
            decay = 1.0 + ((avg_win_rate - 0.5) * 0.4)
        else:
            decay = 1.0 - ((0.5 - avg_win_rate) * 0.4)
        
        return max(0.8, min(1.2, decay))
    
    def _update_strategy_weight(self, strategy_name: str) -> None:
        """Update strategy weight based on performance."""
        
        if strategy_name not in self.strategy_performance:
            return
        
        perf = self.strategy_performance[strategy_name]
        
        if perf["trades"] < 5:
            # Not enough data, keep default weight
            return
        
        # Calculate weight based on win rate and average PnL
        win_rate_weight = perf["win_rate"]
        pnl_weight = min(1.0, max(0.0, perf["avg_pnl"] / 0.01))  # Normalize
        
        # Combined weight (0.5 to 1.5)
        new_weight = 0.5 + (win_rate_weight * 0.5) + (pnl_weight * 0.5)
        
        self.strategy_weights[strategy_name] = max(0.5, min(2.0, new_weight))
    
    def _initialize_default_weights(self) -> None:
        """Initialize default weights for all strategies."""
        from strategies import (
            EMACrossover, SMACrossover, TripleMA, SupertrendStrategy,
            DonchianBreakout, IchimokuBreakout, ParabolicSAR,
            RSIReversal, StochasticReversal, BollingerReversion,
            KeltnerReversion, ZScoreReversion, VWAPReversion,
            ATRBreakout, LondonNYRangeBreakout, VolumeExpansionBreakout,
            MACDHistogramExpansion, MomentumDivergence,
            ATRCompression, BollingerSqueeze, VolatilityRegimeShift,
            VolatilityPercentile,
            HigherHighLowerLow, BreakOfStructure, LiquiditySweep,
            SupportResistanceClustering, FibonacciConfluence,
            OrderBlockDetection, FairValueGap,
            MultiTimeframeConfirmation, TimeframeWeightScoring
        )
        
        # Set default weights (all equal)
        strategies = [
            EMACrossover, SMACrossover, TripleMA, SupertrendStrategy,
            DonchianBreakout, IchimokuBreakout, ParabolicSAR,
            RSIReversal, StochasticReversal, BollingerReversion,
            KeltnerReversion, ZScoreReversion, VWAPReversion,
            ATRBreakout, LondonNYRangeBreakout, VolumeExpansionBreakout,
            MACDHistogramExpansion, MomentumDivergence,
            ATRCompression, BollingerSqueeze, VolatilityRegimeShift,
            VolatilityPercentile,
            HigherHighLowerLow, BreakOfStructure, LiquiditySweep,
            SupportResistanceClustering, FibonacciConfluence,
            OrderBlockDetection, FairValueGap,
            MultiTimeframeConfirmation, TimeframeWeightScoring
        ]
        
        for strategy in strategies:
            self.strategy_weights[strategy.__name__] = 1.0
            self.strategy_performance[strategy.__name__] = {
                "trades": 0,
                "wins": 0,
                "total_pnl": 0.0,
                "win_rate": 0.0,
                "avg_pnl": 0.0
            }
    
    def get_ensemble_status(self) -> Dict[str, Any]:
        """Get ensemble layer status."""
        return {
            "agreement_threshold": self.agreement_threshold,
            "min_confidence": self.min_confidence,
            "total_strategies": len(self.strategy_weights),
            "strategy_weights": self.strategy_weights,
            "strategy_performance": self.strategy_performance
        }
    
    def persist_weights(self, filepath: str) -> None:
        """Persist strategy weights to file."""
        data = {
            "weights": self.strategy_weights,
            "performance": self.strategy_performance
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_weights(self, filepath: str) -> None:
        """Load strategy weights from file."""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            self.strategy_weights = data.get("weights", {})
            self.strategy_performance = data.get("performance", {})
        except Exception as e:
            # If file doesn't exist or is corrupted, use defaults
            self._initialize_default_weights()