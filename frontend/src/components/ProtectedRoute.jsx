import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

// Shows the page only to logged-in users. The backend still checks every request itself.
export default function ProtectedRoute({ children }) {
  const { user } = useAuth();
  return user ? children : <Navigate to="/login" replace />;
}
