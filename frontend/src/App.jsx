import { Routes, Route, Link } from "react-router-dom";
import OrderPage from "./pages/OrderPage.jsx";
import ClubDashboard from "./pages/ClubDashboard.jsx";
import CancellationStatus from "./pages/CancellationStatus.jsx";
import History from "./pages/History.jsx";
import Login from "./pages/Login.jsx";

export default function App() {
  return (
    <>
      <nav>
        <Link to="/">Order</Link>
        <Link to="/dashboard">Club Dashboard</Link>
        <Link to="/history">History</Link>
        <Link to="/login">Login</Link>
      </nav>
      <Routes>
        <Route path="/" element={<OrderPage />} />
        <Route path="/dashboard" element={<ClubDashboard />} />
        <Route path="/cancellation/:id" element={<CancellationStatus />} />
        <Route path="/history" element={<History />} />
        <Route path="/login" element={<Login />} />
      </Routes>
    </>
  );
}
