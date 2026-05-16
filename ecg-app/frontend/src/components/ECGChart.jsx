// Plotly chart component
import React from 'react';
import Plot from 'react-plotly.js';

export default function ECGChart({ chartData }) {
    if (!chartData) return null;
    const traces = Object.entries(chartData.leads).map(([lead, signal]) => ({
        x: chartData.time,
        y: signal,
        type: "scatter",
        mode: "lines",
        name: lead,
    }));
    return (
        <Plot
            data={traces}
            layout={{
                title: "12-Lead ECG",
                xaxis: { title: "Time (s)" },
                yaxis: { title: "mV" },
            }}
            style={{ width: "100%", height: "600px" }}
        />    
    );
}