import { useNavigate } from "react-router-dom";
import { useState } from "react";
import {
  FiUser,
  FiUpload,
  FiLogOut,
  FiHelpCircle,
  FiClock,
  FiMenu,
} from "react-icons/fi";

export default function Sidebar() {
  const [open, setOpen] = useState(true); // 開關
  const navigate = useNavigate();

  // 菜單內容
  const menu = [
    { label: "User setting", icon: <FiUser />, onClick: () => {} },
    { label: "Upload data", icon: <FiUpload />, onClick: () => {} },
    {
      label: "Ask Question",
      icon: <FiHelpCircle />,
      onClick: () => navigate("/ask"),
    },
    { label: "History", icon: <FiClock />, onClick: () => {} },
  ];

  return (
    <div
      className={`transition-all duration-300 ${
        open ? "w-72" : "w-16"
      } bg-[#e8ebfc] min-h-screen flex flex-col`}
    >
      <div
        className={`${
          !open ? "w-[30px]" : ""
        } h-[50px] flex items-center justify-end pr-[5px]`}
      >
        <button
          onClick={() => setOpen(!open)}
          className="bg-[#aab4f8] rounded-full w-[50px] h-[30px] flex items-center justify-center border border-[#aab4f8] shadow"
          style={{ zIndex: 2 }}
          tabIndex={0}
        >
          <FiMenu size={22} />
        </button>
      </div>
      <div className="flex-1 mt-14">
        {menu.map((item) => (
          <div
            key={item.label}
            className={`flex items-center gap-3 px-4 py-3 hover:bg-[#d6dafb] cursor-pointer transition`}
            onClick={item.onClick}
            tabIndex={0}
          >
            {item.icon}
            {open && (
              <span
                className="text-lg"
                style={{ fontFamily: "'Comic Sans MS', cursive" }}
              >
                {item.label}
              </span>
            )}
          </div>
        ))}
      </div>
      <div className="mb-5 px-4">
        <div
          className="flex items-center gap-3 cursor-pointer text-black hover:text-red-500"
          onClick={() => navigate("/")}
          tabIndex={0}
        >
          <FiLogOut />
          {open && (
            <span
              className="text-lg"
              style={{ fontFamily: "'Comic Sans MS', cursive" }}
            >
              Log out
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
