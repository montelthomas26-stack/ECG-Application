#!/usr/bin/env python3
"""
Fixed ECG Processor — 12-lead hospital-style chart + HRV analysis
Usage:
    python process_ecg_fixed.py --input Normal_ECG.csv --outdir ./ecg_results --fs 500
"""
import os
import argparse
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy.signal import butter, filtfilt, find_peaks

# ── Filtering ────────────────────────────────────────────────────────────────
# Butterworth bandpass filters smooth out a curve, removing high-frequency noise and low-frequency drift.

def butter_bandpass(lowcut, highcut, fs, order=4):
    nyq = 0.5 * fs
    b, a = butter(order, [lowcut / nyq, highcut / nyq], btype="band")
    return b, a

def filter_lead(sig, fs):
    """Bandpass 0.5–40 Hz then z-score."""
    sig = sig - np.median(sig)
    b, a = butter_bandpass(0.5, 40.0, fs, order=3)
    filt = filtfilt(b, a, sig)
    return filt

# ── R-peak detection ─────────────────────────────────────────────────────────
# R-peaks are the prominent upward deflections in the ECG corresponding to ventricular depolarization.

def detect_rpeaks(sig, fs):
    """Detect R-peaks on a filtered (but not z-scored) lead."""
    z = (sig - np.mean(sig)) / (np.std(sig) + 1e-12)
    min_dist = max(1, int(0.25 * fs))          # 250 ms refractory
    height   = np.percentile(z, 80)            # top 20 % of signal
    prom     = 0.4 * (np.max(z) - np.min(z))

    peaks, _ = find_peaks(z, distance=min_dist, height=height, prominence=prom)

    # relax if too few peaks
    if len(peaks) < 3:
        peaks, _ = find_peaks(z, distance=min_dist,
                               height=np.mean(z) + 0.2 * np.std(z),
                               prominence=0.2 * np.std(z))
    return peaks

# ── HRV metrics ───────────────────────────────────────────────────────────────
# HRV (heart rate variability) metrics quantify the variation in time intervals between heartbeats.

def compute_hrv(rr_s):
    if len(rr_s) < 2:
        return {"n_rr": 0, "mean_rr_ms": np.nan, "mean_hr_bpm": np.nan,
                "sdnn_ms": np.nan, "rmssd_ms": np.nan, "pnn50_%": np.nan}
    rr_ms   = rr_s * 1000.0
    diff_ms = np.diff(rr_ms)
    return {
        "n_rr":        len(rr_s),
        "mean_rr_ms":  float(np.mean(rr_ms)),
        "mean_hr_bpm": float(60_000.0 / np.mean(rr_ms)),
        "sdnn_ms":     float(np.std(rr_ms, ddof=1)),
        "rmssd_ms":    float(np.sqrt(np.mean(diff_ms**2))),
        "pnn50_%":     float(100 * np.sum(np.abs(diff_ms) > 50) / max(1, len(diff_ms))),
    }

# ── Hospital-style 12-lead chart ──────────────────────────────────────────────

LEAD_LAYOUT = [
    ["I",   "AVR", "V1", "V4"],
    ["II",  "AVL", "V2", "V5"],
    ["III", "AVF", "V3", "V6"],
]

# plot_12lead() takes the filtered leads, time array, detected peaks, sampling frequency, and output path to create a 12-lead ECG chart. 
# Each subplot corresponds to a lead, with R-peaks marked in red. 
# The grid is styled to resemble traditional hospital ECG charts.

def plot_12lead(filtered_leads, time, peaks_on_lead, fs, outpath):
    """
    Classic hospital 3-row × 4-column 12-lead layout with red R-peak markers.
    Paper-like cream background with ECG-green grid (0.2 s × 0.5 mV).
    """
    n_rows, n_cols = 3, 4
    fig = plt.figure(figsize=(20, 9), facecolor="#FFFDE7")

    gs = gridspec.GridSpec(n_rows, n_cols, figure=fig,
                           hspace=0.55, wspace=0.35,
                           left=0.05, right=0.98, top=0.92, bottom=0.08)

    for r, row in enumerate(LEAD_LAYOUT):
        for c, lead in enumerate(row):
            ax = fig.add_subplot(gs[r, c])
            ax.set_facecolor("#FFFDE7")

            sig  = filtered_leads[lead]
            t    = time
            pksi = peaks_on_lead.get(lead, np.array([], dtype=int))

            # grid — major every 0.2 s, minor every 0.04 s
            ax.grid(which="major", color="#E57373", linewidth=0.6, alpha=0.5)
            ax.grid(which="minor", color="#EF9A9A", linewidth=0.3, alpha=0.3)
            ax.minorticks_on()
            ax.set_xticks(np.arange(0, t[-1] + 0.2, 0.2))
            ax.xaxis.set_minor_locator(plt.MultipleLocator(0.04))

            ax.plot(t, sig, color="#1565C0", linewidth=0.9, zorder=3)

            if len(pksi):
                ax.scatter(t[pksi], sig[pksi],
                           color="red", s=18, zorder=5, label="R")

            ax.set_xlim(t[0], t[-1])
            margin = 0.3 * (np.max(np.abs(sig)) + 1e-6)
            ax.set_ylim(np.min(sig) - margin, np.max(sig) + margin)

            ax.set_title(lead, fontsize=10, fontweight="bold",
                         color="#B71C1C", pad=2)
            ax.set_xlabel("Time (s)", fontsize=6, labelpad=1)
            ax.set_ylabel("mV", fontsize=6, labelpad=1)
            ax.tick_params(labelsize=5)

    fig.suptitle("12-Lead ECG — Hospital Chart View", fontsize=14,
                 fontweight="bold", color="#1A237E", y=0.97)
    plt.savefig(outpath, dpi=180, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {outpath}")

# ── HRV / rhythm plots ────────────────────────────────────────────────────────

# plot_hrv() creates three subplots: a tachogram of RR intervals, an instantaneous heart rate plot, and a histogram of RR intervals.
def plot_hrv(rr_s, peak_times, outpath):
    fig, axes = plt.subplots(1, 3, figsize=(16, 4), facecolor="white")

    # 1 — RR tachogram
    if len(rr_s) > 0:
        axes[0].plot(peak_times[1:], rr_s * 1000, marker="o",
                     ms=4, color="#1565C0", linewidth=1)
        axes[0].set_xlabel("Time (s)")
        axes[0].set_ylabel("RR interval (ms)")
        axes[0].set_title("RR Tachogram")
        axes[0].grid(alpha=0.3)

    # 2 — Instantaneous HR
    if len(rr_s) > 0:
        hr = 60.0 / rr_s
        axes[1].plot(peak_times[1:], hr, marker="s",
                     ms=4, color="#C62828", linewidth=1)
        axes[1].set_xlabel("Time (s)")
        axes[1].set_ylabel("Heart Rate (bpm)")
        axes[1].set_title("Instantaneous Heart Rate")
        axes[1].grid(alpha=0.3)

    # 3 — RR histogram
    if len(rr_s) > 0:
        axes[2].hist(rr_s * 1000, bins=max(5, len(rr_s) // 3),
                     color="#1B5E20", edgecolor="white", alpha=0.8)
        axes[2].set_xlabel("RR interval (ms)")
        axes[2].set_ylabel("Count")
        axes[2].set_title("RR Interval Distribution")
        axes[2].grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(outpath, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {outpath}")

# ── Main ──────────────────────────────────────────────────────────────────────

# The main() function orchestrates the entire ECG processing pipeline. 
# It parses command-line arguments, loads the data, filter, detects R-peaks, computes HRV, saves results to CSV files, and generates the 12-lead chart and HRV plots.

# This script can be run from the command line, specifying the input CSV file, output directory, sampling frequency, and which lead to use for R-peak detection.
def main():
    parser = argparse.ArgumentParser(description="ECG processor")
    parser.add_argument("--input",  required=True, help="Input CSV path")
    parser.add_argument("--outdir", default="./ecg_results")
    parser.add_argument("--fs",     type=float, default=500,
                        help="Sampling frequency in Hz (default 500)")
    parser.add_argument("--rpeak_lead", default="II",
                        help="Which lead to use for R-peak / HRV (default II)")
    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    fs = float(args.fs)

    # ── Load ──────────────────────────────────────────────────────────────────
    df = pd.read_csv(args.input)
    leads_present = [c for c in ["I","II","III","AVR","AVL","AVF",
                                  "V1","V2","V3","V4","V5","V6"]
                     if c in df.columns]
    if not leads_present:
        raise ValueError(f"No standard lead columns found. Columns: {df.columns.tolist()}")

    n_samples = len(df)
    time      = np.arange(n_samples) / fs        # seconds

    print(f"Loaded {n_samples} samples, {len(leads_present)} leads @ {fs} Hz")
    print(f"Duration: {time[-1]:.2f} s")

    # ── Filter all leads ──────────────────────────────────────────────────────
    filtered = {lead: filter_lead(df[lead].values.astype(float), fs)
                for lead in leads_present}

    # ── R-peak detection on chosen lead ───────────────────────────────────────
    rpeak_lead = args.rpeak_lead if args.rpeak_lead in leads_present else leads_present[0]
    peaks      = detect_rpeaks(filtered[rpeak_lead], fs)

    # apply peaks to every lead for marker display
    peaks_all = {lead: peaks for lead in leads_present}

    peak_times = time[peaks] if len(peaks) else np.array([])
    rr         = np.diff(peak_times) if len(peak_times) >= 2 else np.array([])
    hrv        = compute_hrv(rr)

    print(f"\nR-peaks detected ({rpeak_lead}): {len(peaks)}")
    print("HRV summary:")
    for k, v in hrv.items():
        print(f"  {k}: {v:.3f}" if isinstance(v, float) else f"  {k}: {v}")

    # ── Save CSVs ─────────────────────────────────────────────────────────────
    pd.DataFrame({"peak_index": peaks, "peak_time_s": peak_times}).to_csv(
        os.path.join(args.outdir, "ecg_rpeaks.csv"), index=False)
    pd.DataFrame([hrv]).to_csv(
        os.path.join(args.outdir, "ecg_hrv_summary.csv"), index=False)
    print(f"\nCSVs saved to {args.outdir}/")

    # ── Plots ─────────────────────────────────────────────────────────────────
    print("\nGenerating plots…")
    plot_12lead(filtered, time, peaks_all, fs,
                os.path.join(args.outdir, "ecg_12lead_chart.png"))
    plot_hrv(rr, peak_times,
             os.path.join(args.outdir, "ecg_hrv_plots.png"))
    print("\nDone.")

def process_ecg(inputPath, outputDir, fs=500, rpeak_lead="II"):
    os.makedirs(outputDir, exist_ok=True)
    fs = float(fs)

    # ── Load ──────────────────────────────────────────────────────────────────
    df = pd.read_csv(inputPath)
    leads_present = [c for c in ["I","II","III","AVR","AVL","AVF",
                                  "V1","V2","V3","V4","V5","V6"]
                     if c in df.columns]
    if not leads_present:
        raise ValueError(f"No standard lead columns found. Columns: {df.columns.tolist()}")

    n_samples = len(df)
    time      = np.arange(n_samples) / fs        # seconds

    print(f"Loaded {n_samples} samples, {len(leads_present)} leads @ {fs} Hz")
    print(f"Duration: {time[-1]:.2f} s")

    # ── Filter all leads ──────────────────────────────────────────────────────
    filtered = {lead: filter_lead(df[lead].values.astype(float), fs)
                for lead in leads_present}

    # ── R-peak detection on chosen lead ───────────────────────────────────────
    rpeak_lead = rpeak_lead if rpeak_lead in leads_present else leads_present[0]
    peaks      = detect_rpeaks(filtered[rpeak_lead], fs)

    # apply peaks to every lead for marker display
    peaks_all = {lead: peaks for lead in leads_present}

    peak_times = time[peaks] if len(peaks) else np.array([])
    rr         = np.diff(peak_times) if len(peak_times) >= 2 else np.array([])
    hrv        = compute_hrv(rr)

    print(f"\nR-peaks detected ({rpeak_lead}): {len(peaks)}")
    print("HRV summary:")
    for k, v in hrv.items():
        print(f"  {k}: {v:.3f}" if isinstance(v, float) else f"  {k}: {v}")

    # ── Save CSVs ─────────────────────────────────────────────────────────────
    pd.DataFrame({"peak_index": peaks, "peak_time_s": peak_times}).to_csv(
        os.path.join(outputDir, "ecg_rpeaks.csv"), index=False)
    pd.DataFrame([hrv]).to_csv(
        os.path.join(outputDir, "ecg_hrv_summary.csv"), index=False)
    print(f"\nCSVs saved to {outputDir}/")

    # ── Plots ─────────────────────────────────────────────────────────────────
    print("\nGenerating plots…")
    plot_12lead(filtered, time, peaks_all, fs,
                os.path.join(outputDir, "ecg_12lead_chart.png"))
    plot_hrv(rr, peak_times,
             os.path.join(outputDir, "ecg_hrv_plots.png"))
    print("\nDone.")

if __name__ == "__main__":
    main()


    
