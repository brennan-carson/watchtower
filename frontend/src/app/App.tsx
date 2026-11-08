import { BrowserRouter, Route, Routes } from "react-router-dom";

import { Layout } from "../components/Layout";
import { HealthStatus } from "../features/health/HealthStatus";

export function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<HealthStatus />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
