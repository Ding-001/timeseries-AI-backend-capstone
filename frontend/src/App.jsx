import { BrowserRouter, Routes, Route } from "react-router-dom";
import { UserProvider } from "./UserContext";
import UserSetting from "./UserSetting";
import UploadData from "./UploadData";
import Login from "./Login";
import AskQuestion from "./AskQuestion";
import Result from "./Result";
import Booking from "./Booking";
import ProtectedRoute from "./ProtectedRoute";
import "./index.css";
import SmartAssistant from "./SmartAssistant";
import "./AssistantWidget.css";
import History from "./History";

export default function App() {
  return (
    <UserProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Login />} />
          <Route path="/ask" element={
            <ProtectedRoute>
              <AskQuestion />
            </ProtectedRoute>
          } />
          <Route path="/result" element={
            <ProtectedRoute>
              <Result />
            </ProtectedRoute>
          } />
          <Route path="/user" element={
            <ProtectedRoute>
              <UserSetting />
            </ProtectedRoute>
          } />
          <Route path="/upload" element={
            <ProtectedRoute>
              <UploadData />
            </ProtectedRoute>
          } />
          <Route path="/booking" element={
            <ProtectedRoute>
              <Booking />
            </ProtectedRoute>
          } />
          <Route path="/history" element={
            <ProtectedRoute>
              <History />
            </ProtectedRoute>
          } />
        </Routes>
        <SmartAssistant />
      </BrowserRouter>
    </UserProvider>
  );
}