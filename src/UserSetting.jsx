import React from "react";

export default function UserSetting() {
  return (
    <div className="min-h-screen w-screen bg-[#f0f0ff] flex flex-col">
      {/* Header */}
      <div className="w-full bg-[#aab4f8] text-center py-[36px] border-b border-[#888] shadow-sm">
        <span className="text-black font-bold tracking-widest italic text-2xl" style={{ fontFamily: "'Comic Sans MS', cursive", letterSpacing: "0.12em" }}>
          CODE DANCE
        </span>
      </div>
      <div className="flex-1 flex flex-col items-center justify-center">
        <div className="bg-[#fef4dd] p-[40px] rounded-3xl shadow max-w-xl w-full">
          <h2 className="text-2xl mb-[24px] font-semibold text-center" style={{ fontFamily: "'Comic Sans MS', cursive" }}>User Setting</h2>
          {/* 你可以根據需要加上更多個人資料設定的欄位 */}
          <form className="space-y-[16px]">
            <div>
              <label className="block font-bold mb-[4px]">Name</label>
              <input className="w-full border rounded px-[12px] py-[8px]" placeholder="Your Name" />
            </div>
            <div>
              <label className="block font-bold mb-[4px]">Email</label>
              <input className="w-full border rounded px-[12px] py-[8px]" placeholder="Your Email" />
            </div>
            <button type="submit" className="mt-[16px] w-full bg-[#aab4f8] py-[8px] rounded-xl font-bold border border-black hover:bg-[#90a3f8]">
              Save
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
