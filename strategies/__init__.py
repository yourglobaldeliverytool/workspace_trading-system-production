from .base import BaseStrategy, Signal, SignalOutput
from .trend_following import (
    EMACrossover, SMACrossover, TripleMA, SupertrendStrategy,
    DonchianBreakout, IchimokuBreakout, ParabolicSAR
)
from .mean_reversion import (
    RSIReversal, StochasticReversal, BollingerReversion,
    KeltnerReversion, ZScoreReversion, VWAPReversion
)
from .breakout import (
    ATRBreakout, LondonNYRangeBreakout, VolumeExpansionBreakout,
    MACDHistogramExpansion, MomentumDivergence
)
from .volatility import (
    ATRCompression, BollingerSqueeze, VolatilityRegimeShift,
    VolatilityPercentile
)
from .market_structure import (
    HigherHighLowerLow, BreakOfStructure, LiquiditySweep,
    SupportResistanceClustering, FibonacciConfluence,
    OrderBlockDetection, FairValueGap
)
from .multi_timeframe import (
    MultiTimeframeConfirmation, TimeframeWeightScoring
)

__all__ = [
    'BaseStrategy', 'Signal', 'SignalOutput',
    # Trend Following
    'EMACrossover', 'SMACrossover', 'TripleMA', 'SupertrendStrategy',
    'DonchianBreakout', 'IchimokuBreakout', 'ParabolicSAR',
    # Mean Reversion
    'RSIReversal', 'StochasticReversal', 'BollingerReversion',
    'KeltnerReversion', 'ZScoreReversion', 'VWAPReversion',
    # Breakout
    'ATRBreakout', 'LondonNYRangeBreakout', 'VolumeExpansionBreakout',
    'MACDHistogramExpansion', 'MomentumDivergence',
    # Volatility
    'ATRCompression', 'BollingerSqueeze', 'VolatilityRegimeShift',
    'VolatilityPercentile',
    # Market Structure
    'HigherHighLowerLow', 'BreakOfStructure', 'LiquiditySweep',
    'SupportResistanceClustering', 'FibonacciConfluence',
    'OrderBlockDetection', 'FairValueGap',
    # Multi-Timeframe
    'MultiTimeframeConfirmation', 'TimeframeWeightScoring'
]