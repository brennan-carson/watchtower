import { BrowserRouter, Route, Routes } from "react-router-dom";

import { Layout } from "../components/Layout";
import { MonitorDashboard } from "../features/monitors/MonitorDashboard";

export function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<MonitorDashboard />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
