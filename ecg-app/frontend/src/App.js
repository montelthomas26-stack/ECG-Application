import './App.css';
import {useState} from 'react';
import Papa from 'papaparse';

function App() {

  const [csvData, setCsvData] = useState([]);

  // Handle CSV Upload
  const handleFileUpload = (event) => {
    const file = event.target.files[0];

    if (!file) return;
    //File upload handling
    Papa.parse(file, {
      header: true,
      skipEmptyLines: true,
      complete: (results) => {
        setCsvData(results.data);
      },
    });
  };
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
            <p>
              Create Below
            </p>
          </div>
          <div className= "card"> {/* Creation of CSV Button */}
            <h2> Upload CSV</h2> 
            
            <input
            type="file"
            accept=".csv"
            onChange={handleFileUpload}
            />
            {/* Scrollable CSV Table*/}
            {csvData.length > 0 && (
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      {Object.keys(csvData[0]).map((key) => (
                        <th key={key}></th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {csvData.map((row, index) => (
                      <tr key={index}>
                        {Object.values(row).map((value, i) =>(
                          <td key={i}>{value}</td>
                        ))}
                    </tr>
                    ))}
                  </tbody>
                </table>
              </div>

            )}
          </div>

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