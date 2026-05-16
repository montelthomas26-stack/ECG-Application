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

# plot_12lead() takes the filtered leads, time array, detected peaks and returns a data dictionary.
def plot_12lead(filtered_leads, time, peaks_all):
    return{
        "time": time.tolist(),
        "leads": {lead: sig.tolist() for lead, sig in filtered_leads.items()},
        "peaks": {lead: idx.tolist() for lead, idx in peaks_all.items()}
    }

# ── HRV / rhythm plots ────────────────────────────────────────────────────────

# plot_hrv() creates three subplots: a tachogram of RR intervals, an instantaneous heart rate plot, and a histogram of RR intervals.
def plot_hrv(rr_s, peak_times):
    return {
        "rr_intervals_s": rr_s.tolist(),
        "peak_times_s": peak_times.tolist(),
    }

# ── Main ──────────────────────────────────────────────────────────────────────

# The main() function orchestrates the entire ECG processing pipeline. 
# It parses command-line arguments, loads the data, filter, detects R-peaks, computes HRV, and returns data for plotting.

# This script can be run from the command line, specifying the input CSV file, output directory, sampling frequency, and which lead to use for R-peak detection.

def process_ecg(inputPath, fs=500, rpeak_lead="II"):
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

    # ── Plots ─────────────────────────────────────────────────────────────────
    print("\nSaving data points...")
    chart_data = plot_12lead(filtered, time, peaks_all)
    hrv_data   = plot_hrv(rr, peak_times)
    print("\nDone.")

    return {
        "chart_data": chart_data,
        "hrv_data": hrv_data,
        "hrv_summary": hrv,
    }



    
