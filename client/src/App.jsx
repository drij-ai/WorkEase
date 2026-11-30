import { useAuth } from './context/AuthContext.jsx';
import Login from './pages/Login.jsx';
import EmployeeDashboard from './pages/EmployeeDashboard.jsx';
import AdminDashboard from './pages/AdminDashboard.jsx';

// Role-based redirect: admin -> AdminDashboard, employee -> EmployeeDashboard
export default function App() {
  const { user, logout } = useAuth();
  if (!user) return <Login />;
  return (
    <>
      <header className="top">
        <strong>WorkEase</strong>
        <span>{user.name} · {user.role === 'admin' ? 'Admin / HR' : 'Employee'}</span>
        <button className="ghost" onClick={logout}>Log out</button>
      </header>
      <main>{user.role === 'admin' ? <AdminDashboard /> : <EmployeeDashboard />}</main>
    </>
  );
}
