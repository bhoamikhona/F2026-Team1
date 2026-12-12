import { Routes, Route, Outlet } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import Footer from "./components/Footer.jsx";

import Login from "./pages/Login.jsx";
import Home from "./pages/Home.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import History from "./pages/History.jsx";
import About from "./pages/About.jsx";
import Upload from "./pages/Upload.jsx";
import Results from "./pages/Results.jsx";
import Record from "./pages/Record.jsx";
import Patients from "./pages/Patients.jsx";
import NewPatient from "./pages/NewPatient.jsx";
import Patient from "./pages/Patient.jsx";
import StyleReference from "./pages/StyleReference.jsx";
import RequireAuth from "./components/auth/RequireAuth.jsx";
import LoadingScreen from "./components/LoadingScreen.jsx";
import useAuth from "./hooks/useAuth.js";

import "./styles/global.css";

function AppLayout() {
  return (
    <>
      <Navbar />
      <Outlet />
      <Footer />
    </>
  );
}

function App() {
  const { isLoading } = useAuth();

  if (isLoading) {
    return (
      <LoadingScreen
        title="Starting DUAL"
        message="Waking up the server. This can take up to a minute after a quiet period."
      />
    );
  }

  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route element={<AppLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/about" element={<About />} />
        <Route path="/style" element={<StyleReference />} />

        <Route element={<RequireAuth />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/history" element={<History />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/results/:id" element={<Results />} />
          <Route path="/results/:id/record" element={<Record />} />
          <Route path="/patients" element={<Patients />} />
          <Route path="/patients/new" element={<NewPatient />} />
          <Route path="/patients/:id" element={<Patient />} />
        </Route>
      </Route>
    </Routes>
  );
}

export default App;
