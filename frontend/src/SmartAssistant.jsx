import React, { useState } from "react";
import "./AssistantWidget.css";
import { useUser } from "./UserContext";

export default function AssistantWidget() {
  const [showDialog, setShowDialog] = useState(false);
  const [isClicked, setIsClicked] = useState(false);
  const { isDarkMode } = useUser();
  const theme = isDarkMode ? "dark" : "light";

  const handleClick = () => {
    setIsClicked(true);
    setShowDialog(true);
    setTimeout(() => setIsClicked(false), 200);
  };

  return (
    <div className="assistant-container">
      {showDialog && (
        <div className="assistant-dialog">
          <div className="dialog-content">
            <div className="dialog-header">
              <span>Outside Temperature</span>
            </div>
            <div className="dialog-temp">20°C</div>
          </div>
          <div className="dialog-arrow" />
        </div>
      )}

      <div
        className={`assistant-avatar ${isClicked ? "clicked" : ""}`}
        onClick={handleClick}
        onMouseEnter={() => setShowDialog(true)}
        onMouseLeave={() => setShowDialog(false)}
      >
        <img
          src={theme === "dark" ? "/cyberpunk-bear.png" : "/cyberpunk-bear-light.png"}
          alt="Assistant Bear"
          className="assistant-image"
        />
        {/* 其餘 ping/glow 同前 */}
      </div>
    </div>
  );
}

