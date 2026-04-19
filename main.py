import numpy as np 
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from sscws.sscws import SscWs
from sscws.timeinterval import TimeInterval
from datetime import datetime, timedelta, timezone
 
 
CANDIDATES = ["ace", "wind", "iss", "themisa"]
EARTH_RADIUS_KM = 6_371.0
 
 
class ArtemisAnalyzer:
 
    def __init__(self):
        self.ssc = SscWs()
 
    def fetch_data(self) -> tuple[str, pd.DataFrame]:
        """Try each candidate and return (spacecraft_id, DataFrame)."""
        end   = datetime.now(timezone.utc) - timedelta(days=45)
        start = end - timedelta(days=5)
        interval = TimeInterval(start, end)
 
        print(f"Requesting: {start.date()} -> {end.date()} UTC\n")
 
        for sc_id in CANDIDATES:
            print(f"   Trying '{sc_id}' ...", end=" ", flush=True)
            try:
                # Confirmed: interval passed directly, NOT in a list
                result = self.ssc.get_locations([sc_id], interval)
 
                # Confirmed: result is a plain dict
                data_arr = result.get("Data")
 
                # NumPy-safe emptiness check
                if data_arr is None or len(data_arr) == 0:
                    print("no data")
                    continue
 
                node = data_arr[0]  # confirmed dict
 
                # Confirmed: Time is a numpy array of datetimes
                times = node.get("Time")
                if times is None or len(times) == 0:
                    print("empty Time")
                    continue
 
                # Confirmed: Coordinates is a numpy array; [0] is a dict
                coords_arr = node.get("Coordinates")
                if coords_arr is None or len(coords_arr) == 0:
                    print("empty Coordinates")
                    continue
 
                coord = coords_arr[0]   # the single GSE coordinate dict
                x = coord.get("X")
                y = coord.get("Y")
                z = coord.get("Z")
 
                if x is None or len(x) == 0:
                    print("empty X")
                    continue
 
                print(f"OK  ({len(times)} points)")
                df = self._build_dataframe(times, x, y, z)
                return sc_id, df
 
            except Exception as exc:
                print(f"error - {exc}")
                continue
 
        print("\nNo real data retrieved. Generating synthetic orbit.\n")
        return "synthetic", self._synthetic_data(start, end)
 
    # DataFrame construction 
 
    def _build_dataframe(self, times, x, y, z) -> pd.DataFrame:
        df = pd.DataFrame({
            "time": pd.to_datetime(list(times), utc=True),
            "x_km": list(x),
            "y_km": list(y) if y is not None else [0.0] * len(x),
            "z_km": list(z) if z is not None else [0.0] * len(x),
        })
        df.sort_values("time", inplace=True)
        df.reset_index(drop=True, inplace=True)
 
        # RadialDistance key is always None in API — compute from X/Y/Z
        df["dist_km"] = np.sqrt(df["x_km"]**2 + df["y_km"]**2 + df["z_km"]**2)
        df["alt_km"]  = (df["dist_km"] - EARTH_RADIUS_KM).clip(lower=0.0)
 
        dt = df["time"].diff().dt.total_seconds()
        dx, dy, dz = df["x_km"].diff(), df["y_km"].diff(), df["z_km"].diff()
 
        with np.errstate(divide="ignore", invalid="ignore"):
            vel = np.where(dt > 0,
                           np.sqrt(dx**2 + dy**2 + dz**2) / dt,
                           np.nan)
 
        df["vel_kms"]   = pd.Series(vel).ffill().bfill()
        df["vel_smooth"] = df["vel_kms"].rolling(window=5, min_periods=1).mean()
        return df
 
    # ── Synthetic fallback
 
    def _synthetic_data(self, start, end) -> pd.DataFrame:
        times = pd.date_range(start=start, end=end, periods=500, tz="UTC")
        t = np.linspace(0, 4 * np.pi, 500)
        r = 1_496_000.0
        x = r * np.cos(t)
        y = r * np.sin(t) * 0.1
        z = r * np.sin(t) * 0.05
        return self._build_dataframe(times, x, y, z)
 
    # ── Plot ──────────────────────────────────────────────────────────────────
 
    def plot(self, sc_id: str, df: pd.DataFrame) -> None:
        BG   = "#0d0d1a"
        AX   = "#13132b"
        GRID = "#2a2a4a"
        FG   = "#e0e0ff"
        C1   = "#00d4ff"
        C2   = "#ff6b6b"
 
        plt.style.use("dark_background")
        fig, (ax1, ax2) = plt.subplots(
            2, 1, figsize=(13, 8),
            facecolor=BG, sharex=True,
            gridspec_kw={"hspace": 0.06},
        )
        fig.suptitle(
            f"NASA SSCWeb Telemetry  |  {sc_id.upper()}",
            color=FG, fontsize=15, fontweight="bold", y=0.97,
        )
 
        dist_1000 = df["dist_km"] / 1_000
 
        # Distance panel
        ax1.fill_between(df["time"], dist_1000, alpha=0.15, color=C1)
        ax1.plot(df["time"], dist_1000, color=C1, linewidth=1.8,
                 label="Distance from Earth (x1000 km)")
        ax1.set_facecolor(AX)
        ax1.set_ylabel("Distance  (x1000 km)", color=FG)
        ax1.set_title("Distance from Earth Centre", color=FG, pad=8, fontsize=12)
        ax1.grid(color=GRID, linewidth=0.5, linestyle="--", alpha=0.6)
        ax1.tick_params(colors=FG)
        ax1.legend(facecolor=AX, edgecolor=GRID, labelcolor=FG, fontsize=9)
        for sp in ax1.spines.values():
            sp.set_edgecolor(GRID)
 
        stats = (
            f"Max : {df['dist_km'].max()/1000:,.0f} x1000 km\n"
            f"Min : {df['dist_km'].min()/1000:,.0f} x1000 km\n"
            f"Pts : {len(df):,}"
        )
        ax1.text(0.99, 0.96, stats, transform=ax1.transAxes,
                 va="top", ha="right", fontsize=8, color=FG,
                 bbox=dict(boxstyle="round,pad=0.4", facecolor=BG,
                           edgecolor=GRID, alpha=0.85))
 
        # Velocity panel
        ax2.fill_between(df["time"], df["vel_smooth"], alpha=0.15, color=C2)
        ax2.plot(df["time"], df["vel_smooth"], color=C2, linewidth=1.8,
                 label="Velocity - smoothed (km/s)")
        ax2.set_facecolor(AX)
        ax2.set_ylabel("Velocity  (km/s)", color=FG)
        ax2.set_title("Estimated Velocity", color=FG, pad=8, fontsize=12)
        ax2.grid(color=GRID, linewidth=0.5, linestyle="--", alpha=0.6)
        ax2.tick_params(colors=FG)
        ax2.set_xlabel("Date (UTC)", color=FG)
        ax2.legend(facecolor=AX, edgecolor=GRID, labelcolor=FG, fontsize=9)
        for sp in ax2.spines.values():
            sp.set_edgecolor(GRID)
 
        ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        ax2.xaxis.set_major_locator(mdates.DayLocator(interval=1))
        plt.setp(ax2.xaxis.get_majorticklabels(), rotation=30, ha="right", color=FG)
 
        plt.tight_layout(rect=[0, 0, 1, 0.96])
        out = "telemetry.png"
        fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=BG)
        print(f"\nSaved -> {out}")
        plt.show()
 
 
if __name__ == "__main__":
    analyzer = ArtemisAnalyzer()
    sc_id, df = analyzer.fetch_data()
 
    print(f"\n{'─'*50}")
    print(f"  Spacecraft : {sc_id.upper()}")
    print(f"  Records    : {len(df):,}")
    print(f"  Time range : {df['time'].iloc[0]}  ->  {df['time'].iloc[-1]}")
    print(f"  Dist range : {df['dist_km'].min()/1000:,.0f} - {df['dist_km'].max()/1000:,.0f}  x1000 km")
    print(f"  Avg speed  : {df['vel_smooth'].mean():.3f} km/s")
    print(f"{'─'*50}\n")
 
    analyzer.plot(sc_id, df)
 

