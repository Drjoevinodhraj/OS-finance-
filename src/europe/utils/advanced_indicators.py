import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Union, Any
import ta
from ta.volatility import BollingerBands, AverageTrueRange
from ta.trend import IchimokuIndicator, PSARIndicator, MACD
from ta.momentum import RSIIndicator, StochasticOscillator
import scipy.signal as signal


def calculate_bollinger_bands(df: pd.DataFrame, window: int = 20, window_dev: int = 2) -> pd.DataFrame:
    indicator_bb = BollingerBands(close=df["Close"], window=window, window_dev=window_dev)
    df['bb_high'] = indicator_bb.bollinger_hband()
    df['bb_mid'] = indicator_bb.bollinger_mavg()
    df['bb_low'] = indicator_bb.bollinger_lband()
    df['bb_width'] = indicator_bb.bollinger_wband()
    df['bb_pct_b'] = indicator_bb.bollinger_pband()
    return df


def calculate_ichimoku_cloud(df: pd.DataFrame) -> pd.DataFrame:
    indicator_ichi = IchimokuIndicator(high=df["High"], low=df["Low"])
    df['ichimoku_a'] = indicator_ichi.ichimoku_a()
    df['ichimoku_b'] = indicator_ichi.ichimoku_b()
    df['ichimoku_conversion_line'] = indicator_ichi.ichimoku_conversion_line()
    df['ichimoku_base_line'] = indicator_ichi.ichimoku_base_line()
    df['ichimoku_lagging_line'] = df['Close'].shift(-26)
    return df


def calculate_atr(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    indicator_atr = AverageTrueRange(high=df["High"], low=df["Low"], close=df["Close"], window=window)
    df['atr'] = indicator_atr.average_true_range()
    return df


def calculate_stochastic(df: pd.DataFrame, window: int = 14, smooth_window: int = 3) -> pd.DataFrame:
    indicator_stoch = StochasticOscillator(high=df["High"], low=df["Low"], close=df["Close"],
                                          window=window, smooth_window=smooth_window)
    df['stoch_k'] = indicator_stoch.stoch()
    df['stoch_d'] = indicator_stoch.stoch_signal()
    return df


def calculate_parabolic_sar(df: pd.DataFrame, step: float = 0.02, max_step: float = 0.2) -> pd.DataFrame:
    indicator_psar = PSARIndicator(high=df["High"], low=df["Low"], close=df["Close"],
                                 step=step, max_step=max_step)
    df['psar'] = indicator_psar.psar()
    df['psar_up'] = indicator_psar.psar_up()
    df['psar_down'] = indicator_psar.psar_down()
    df['psar_up_indicator'] = indicator_psar.psar_up_indicator()
    df['psar_down_indicator'] = indicator_psar.psar_down_indicator()
    return df


def calculate_fibonacci_levels(df: pd.DataFrame, period: int = 120) -> Dict[str, float]:
    recent_df = df.tail(period)
    max_price = recent_df["High"].max()
    min_price = recent_df["Low"].min()
    diff = max_price - min_price
    return {
        "0%": min_price,
        "23.6%": min_price + 0.236 * diff,
        "38.2%": min_price + 0.382 * diff,
        "50%": min_price + 0.5 * diff,
        "61.8%": min_price + 0.618 * diff,
        "78.6%": min_price + 0.786 * diff,
        "100%": max_price
    }


def detect_head_and_shoulders(df: pd.DataFrame, window: int = 20) -> Dict[str, Union[bool, Dict[str, int]]]:
    try:
        smooth_close = df['Close'].rolling(window=5).mean().dropna().values
        peaks, _ = signal.find_peaks(smooth_close, distance=window)
        if len(peaks) < 3:
            return {"detected": False}
        troughs, _ = signal.find_peaks(-smooth_close, distance=window)
        if len(troughs) < 2:
            return {"detected": False}

        for i in range(len(peaks) - 2):
            p1, p2, p3 = peaks[i], peaks[i + 1], peaks[i + 2]
            if smooth_close[p2] > smooth_close[p1] and smooth_close[p2] > smooth_close[p3]:
                t1 = next((t for t in troughs if p1 < t < p2), None)
                t2 = next((t for t in troughs if p2 < t < p3), None)
                if t1 is not None and t2 is not None:
                    if abs(smooth_close[t1] - smooth_close[t2]) < 0.03 * smooth_close[t1]:
                        return {
                            "detected": True,
                            "pattern_type": "head_and_shoulders",
                            "positions": {"left_shoulder": int(p1), "head": int(p2), "right_shoulder": int(p3),
                                          "left_trough": int(t1), "right_trough": int(t2)},
                            "neckline_value": float((smooth_close[t1] + smooth_close[t2]) / 2)
                        }

        for i in range(len(troughs) - 2):
            t1, t2, t3 = troughs[i], troughs[i + 1], troughs[i + 2]
            if smooth_close[t2] < smooth_close[t1] and smooth_close[t2] < smooth_close[t3]:
                p1 = next((p for p in peaks if t1 < p < t2), None)
                p2 = next((p for p in peaks if t2 < p < t3), None)
                if p1 is not None and p2 is not None:
                    if abs(smooth_close[p1] - smooth_close[p2]) < 0.03 * smooth_close[p1]:
                        return {
                            "detected": True,
                            "pattern_type": "inverse_head_and_shoulders",
                            "positions": {"left_shoulder": int(t1), "head": int(t2), "right_shoulder": int(t3),
                                          "left_peak": int(p1), "right_peak": int(p2)},
                            "neckline_value": float((smooth_close[p1] + smooth_close[p2]) / 2)
                        }
        return {"detected": False}
    except Exception as e:
        return {"detected": False, "error": str(e)}


def detect_double_top_bottom(df: pd.DataFrame, window: int = 20, threshold: float = 0.03) -> Dict[str, Union[bool, str, Dict]]:
    try:
        smooth_close = df['Close'].rolling(window=5).mean().dropna().values
        peaks, _ = signal.find_peaks(smooth_close, distance=window)
        troughs, _ = signal.find_peaks(-smooth_close, distance=window)

        if len(peaks) >= 2:
            for i in range(len(peaks) - 1):
                if abs(smooth_close[peaks[i]] - smooth_close[peaks[i + 1]]) < threshold * smooth_close[peaks[i]]:
                    middle_troughs = [t for t in troughs if peaks[i] < t < peaks[i + 1]]
                    if middle_troughs:
                        return {
                            "detected": True,
                            "pattern_type": "double_top",
                            "positions": {"first_peak": int(peaks[i]), "second_peak": int(peaks[i + 1]),
                                          "middle_trough": int(middle_troughs[0])},
                            "pattern_value": float((smooth_close[peaks[i]] + smooth_close[peaks[i + 1]]) / 2)
                        }

        if len(troughs) >= 2:
            for i in range(len(troughs) - 1):
                if abs(smooth_close[troughs[i]] - smooth_close[troughs[i + 1]]) < threshold * smooth_close[troughs[i]]:
                    middle_peaks = [p for p in peaks if troughs[i] < p < troughs[i + 1]]
                    if middle_peaks:
                        return {
                            "detected": True,
                            "pattern_type": "double_bottom",
                            "positions": {"first_trough": int(troughs[i]), "second_trough": int(troughs[i + 1]),
                                          "middle_peak": int(middle_peaks[0])},
                            "pattern_value": float((smooth_close[troughs[i]] + smooth_close[troughs[i + 1]]) / 2)
                        }
        return {"detected": False}
    except Exception as e:
        return {"detected": False, "error": str(e)}


def detect_cup_and_handle(df: pd.DataFrame, window: int = 20) -> Dict[str, Union[bool, Dict]]:
    try:
        if len(df) < 60:
            return {"detected": False, "reason": "insufficient_data"}
        smooth_close = df['Close'].rolling(window=5).mean().dropna().values
        peaks, _ = signal.find_peaks(smooth_close, distance=window)
        troughs, _ = signal.find_peaks(-smooth_close, distance=window)
        if len(peaks) < 2 or len(troughs) < 1:
            return {"detected": False, "reason": "insufficient_peaks_troughs"}

        for i in range(len(peaks) - 1):
            p1 = peaks[i]
            cup_troughs = [t for t in troughs if t > p1]
            if not cup_troughs:
                continue
            cup_bottom = cup_troughs[0]
            handle_peaks = [p for p in peaks if p > cup_bottom]
            if len(handle_peaks) < 1:
                continue
            p2 = handle_peaks[0]
            if abs(smooth_close[p1] - smooth_close[p2]) > 0.05 * smooth_close[p1]:
                continue
            handle_troughs = [t for t in troughs if t > p2]
            if not handle_troughs:
                continue
            handle_bottom = handle_troughs[0]
            if (smooth_close[p2] - smooth_close[handle_bottom]) < 0.3 * (smooth_close[p1] - smooth_close[cup_bottom]):
                if handle_bottom < len(smooth_close) - 5:
                    if smooth_close[-1] > smooth_close[p2]:
                        return {
                            "detected": True,
                            "pattern_type": "cup_and_handle",
                            "positions": {"cup_start": int(p1), "cup_bottom": int(cup_bottom),
                                          "cup_end": int(p2), "handle_bottom": int(handle_bottom)}
                        }
        return {"detected": False}
    except Exception as e:
        return {"detected": False, "error": str(e)}


def detect_flag_pennant(df: pd.DataFrame, window: int = 10) -> Dict[str, Union[bool, str, Dict]]:
    try:
        if len(df) < 20:
            return {"detected": False, "reason": "insufficient_data"}
        recent_df = df.tail(20)
        price_change = (recent_df['Close'].iloc[-1] - recent_df['Close'].iloc[0]) / recent_df['Close'].iloc[0]
        if abs(price_change) < 0.05:
            return {"detected": False, "reason": "insufficient_trend"}
        is_bullish = price_change > 0
        consolidation_df = df.tail(window)
        consolidation_high = consolidation_df['High'].max()
        consolidation_low = consolidation_df['Low'].min()
        consolidation_range = (consolidation_high - consolidation_low) / consolidation_low
        if consolidation_range < 0.5 * abs(price_change):
            highs = consolidation_df['High'].values
            lows = consolidation_df['Low'].values
            x = np.arange(len(highs))
            high_slope, _ = np.polyfit(x, highs, 1)
            low_slope, _ = np.polyfit(x, lows, 1)
            if (is_bullish and high_slope < 0 and low_slope > 0) or (not is_bullish and high_slope > 0 and low_slope < 0):
                return {"detected": True, "pattern_type": "pennant", "direction": "bullish" if is_bullish else "bearish"}
            if (abs(high_slope - low_slope) < 0.001) and ((is_bullish and high_slope < 0) or (not is_bullish and high_slope > 0)):
                return {"detected": True, "pattern_type": "flag", "direction": "bullish" if is_bullish else "bearish"}
        return {"detected": False}
    except Exception as e:
        return {"detected": False, "error": str(e)}


def calculate_all_indicators(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    df_copy = df.copy()
    df_copy = calculate_bollinger_bands(df_copy)
    df_copy = calculate_ichimoku_cloud(df_copy)
    df_copy = calculate_atr(df_copy)
    df_copy = calculate_stochastic(df_copy)
    df_copy = calculate_parabolic_sar(df_copy)
    fib_levels = calculate_fibonacci_levels(df_copy)
    patterns = {
        "head_and_shoulders": detect_head_and_shoulders(df_copy),
        "double_top_bottom": detect_double_top_bottom(df_copy),
        "cup_and_handle": detect_cup_and_handle(df_copy),
        "flag_pennant": detect_flag_pennant(df_copy)
    }
    return df_copy, {"fibonacci_levels": fib_levels, "patterns": patterns}
