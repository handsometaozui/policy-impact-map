import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Sidebar } from "./components/Sidebar";
import { AnalyzingPage } from "./pages/AnalyzingPage";
import { HistoryPage } from "./pages/HistoryPage";
import { PolicyLibraryPage } from "./pages/PolicyLibraryPage";
import { ResultPage } from "./pages/ResultPage";
import { StatsPage } from "./pages/StatsPage";

export default function App() {
  return (
    <BrowserRouter>
      <div style={{ display: "flex", minHeight: "100vh" }}>
        <Sidebar />
        <main style={{ flex: 1, minWidth: 0 }}>
          <Routes>
            <Route path="/" element={<Navigate to="/policies" replace />} />
            <Route path="/policies" element={<PolicyLibraryPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/stats" element={<StatsPage />} />
            <Route path="/analyzing/:taskId" element={<AnalyzingPage />} />
            <Route path="/result/:policyId" element={<ResultPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
