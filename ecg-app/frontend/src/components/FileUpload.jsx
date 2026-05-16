// CSV upload button
 import React, { useState } from "react";
 import { uploadECG } from "../services/api";

 export default function FileUpload({ onResults }) {
    const [file, setFile] = useState(null);
    const [loading, setLoading] = useState(false);

    function handleFileChange(e) {
        setFile(e.target.files[0]);
    }

    async function handleUpload() {
        if (!file) return;
        setLoading(true);
        try {
            const results = await uploadECG(file);
            onResults(results);
        } catch (error) {
            alert("Upload failed: " + error.message);
        } finally {
            setLoading(false);
        }
    }

    return (
            <div>
                <input type="file" accept=".csv" onChange={handleFileChange} />
                <button onClick={handleUpload} disabled={!file || loading}>
                    {loading ? "Uploading..." : "Upload"}
                </button>
            </div>
        )
 }