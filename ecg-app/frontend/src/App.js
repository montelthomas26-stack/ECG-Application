import './App.css';
import { useState } from 'react';
import FileUpload from './components/FileUpload';
import ECGChart from './components/ECGChart';

function App() {

  const [results, setResults] = useState(null);

  return (
    <div className="app">
      {/* Sidebar */}
      <aside className="sidebar">
        <h2 className="logo">MyApp</h2>

        <nav className="nav">
          <a href="/">Dashboard</a>
          <a href="/">Users</a>
          <a href="/">Settings</a>
          <a href="/">Reports</a>
        </nav>
      </aside>

      {/* Main Section */}
      <div className="main">
        {/* Header */}
        <header className="header">
          <h1>Dashboard</h1>

          <div className="header-right">
            <button>Profile</button>
          </div>
        </header>

        {/* Page Content */}
        <main className="content">
          <div className="card">
            <h2>Welcome</h2>
            <p>Create Below</p>
          </div>

          <div className="card">
            <h2>Upload ECG</h2>
            <FileUpload onResults={setResults} />
          </div>

          {results && (
            <div className="card">
              <ECGChart chartData={results.chart_data} />
            </div>
          )}

          <div className="card">
            <h2>Quick Stats</h2>
            <p>Add charts, tables, or widgets here.</p>
          </div>
        </main>
      </div>
    </div>
  );
}

export default App;