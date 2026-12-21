from abc import ABC, abstractmethod
import pandas as pd

class MarketDataProvider(ABC):
    @abstractmethod
    def fetch_ohlcv(self, provider_symbol: str, start: str, end: str,
                    interval: str) -> pd.DataFrame:
        """Return timestamp, open, high, low, close, volume columns."""
        raise NotImplementedError
