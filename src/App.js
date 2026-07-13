
import './App.css';
import React, { useState } from "react";
import axios from "axios";
import "bootstrap/dist/css/bootstrap.min.css";

function App() {
  const [flashcards, setFlashcards] = useState([]);
  const [loading, setLoading] = useState(false);
  const [file, setFile] = useState(null);
  const [query, setQuery] = useState("");
  const [summary, setSummary] = useState("");

  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
  };

  const handleUpload = async () => {


  if (!file) {
      alert("Please select a PDF file first!");
      return;
    }

  if (!query) {
    alert("Please enter a query!");
    return;
  }


    setLoading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("query", query);

      // POST request to Flask backend
      const res = await axios.post("http://127.0.0.1:5000/upload", formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });

      setFlashcards(res.data.flashcards);
      //console.log("Flashcards:", res.data.flashcards);
    } catch (err) {
      console.error(err);
      alert("Error uploading file or generating flashcards");
    }
    setLoading(false);
  };

const handleSummarize = async () => {
  if (!file) {
    alert("Please select a PDF file first!");
    return;
  }

  setLoading(true);
  try {
    const formData = new FormData();
    formData.append("file", file);

    // Optional: include query if you want topic-specific summaries
    if (query) {
      formData.append("query", query);
    }

    const res = await axios.post("http://127.0.0.1:5000/summarize", formData
      // headers: {
      //   "Content-Type": "multipart/form-data",
      // },
    );

    setSummary(res.data.summary);
    console.log("summary:", res.data.summary);

  } catch (err) {
    console.error(err);
    alert("Error summarizing PDF");
  }
  setLoading(false);
};


  return (
    <div className="container mt-5">
      <h1 className="mb-4"> Flashcard Generator</h1>

      {/* File input */}
      <input
        type="file"
        accept="application/pdf"
        className="form-control mb-3"
        onChange={handleFileChange}
      />

      <h6>
        Ask question :
      </h6>

      <input
  type="text"
  className="form-control mb-3"
  placeholder="Example: What is deep learning?)"
  value={query}
  onChange={(e) => setQuery(e.target.value)}
/>

      {/* Upload button */}
      <button className="btn btn-primary mb-4" onClick={handleUpload}>
        Upload & Generate Flashcards
      </button>

      <button className="btn btn-success mb-4 ms-2" onClick={handleSummarize}>
       Summarize PDF
</button>


      {loading && <p>Loading...</p>}

      <div className="row">
        {flashcards.map((card, idx) => (
          <div key={idx} className="col-md-4 mb-3">
            <div className="card p-3 shadow-sm">
              <h6 className="fw-bold">{card}</h6>
        
              
            </div>
          </div>
        ))}
      </div>
      <div>
        {summary && (
          <div className="card p-3 shadow-sm mt-4">
    <      h5 className="fw-bold"> Summary</h5>
           <p>{summary}</p>
          </div>
         )}

      </div>
    </div>
  );
}

export default App;
