import { BrowserRouter, Route, Routes } from "react-router-dom";

import Footer from "./components/Footer";
import Navbar from "./components/Navbar";
import Home from "./pages/Home";
import IssueDetails from "./pages/IssueDetails";
import OpenSource from "./pages/OpenSource";
import ProblemDetails from "./pages/ProblemDetails";
import Problems from "./pages/Problems";
import RepositoryDetails from "./pages/RepositoryDetails";

export default function App() {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <Navbar />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/problems" element={<Problems />} />
            <Route path="/problems/:id" element={<ProblemDetails />} />
            <Route path="/opensource" element={<OpenSource />} />
            <Route path="/opensource/repositories/:id" element={<RepositoryDetails />} />
            <Route path="/opensource/issues/:id" element={<IssueDetails />} />
          </Routes>
        </main>
        <Footer />
      </div>
    </BrowserRouter>
  );
}
