import { BrowserRouter, Routes, Route } from "react-router-dom";
import { UserProvider } from "./UserContext";
import UserSetting from "./UserSetting";
import UploadData from "./UploadData";
import Login from "./Login";
import AskQuestion from "./AskQuestion";
import Result from "./Result";
import "./index.css";

export default function App() {
  return (
    <UserProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Login />} />
          <Route path="/ask" element={<AskQuestion />} />
          <Route path="/result" element={<Result />} />
          <Route path="/user" element={<UserSetting />} />
          <Route path="/upload" element={<UploadData />} />
        </Routes>
      </BrowserRouter>
    </UserProvider>
  );
}