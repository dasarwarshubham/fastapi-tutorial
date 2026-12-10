import React, { useState, useEffect } from "react";

function App() {
  const [data, setData] = useState(null);

  const fetchData = async () => {
    await fetch("http://127.0.0.1:8000/")
      .then((res) => res.json())
      .then(data => setData(data.message))
      .catch(error => console.log(error));
  }

  useEffect(() => {
    fetchData();
  }, []);

  return (
    <div>
      <h1>Data</h1>
      {
        data ? (
          <pre>{JSON.stringify(data, null, 2)}</pre>
        ) : (
          <p>Loading...</p>
        )
      }
    </div>
  );
}

export default App;
