import { useState } from "react";

export default function Login() {
  // 登入狀態
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [enrolEmail, setEnrolEmail] = useState("");
  const [error, setError] = useState("");
  const [enrolError, setEnrolError] = useState("");
  const [success, setSuccess] = useState("");
  const [accounts, setAccounts] = useState([]);
  const [enrolled, setEnrolled] = useState(false);

  // 註冊步驟2
  const [step2, setStep2] = useState(false);
  const [name, setName] = useState("");
  const [role, setRole] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [step2Error, setStep2Error] = useState("");
  // 儲存註冊資料顯示
  const [enrolInfo, setEnrolInfo] = useState(null);

  // Email 檢查
  function isValidEmail(email) {
    return /\S+@\S+\.\S+/.test(email);
  }

  // 登入
  const handleSignIn = (e) => {
    if (e) e.preventDefault();
    setError("");
    setSuccess("");
    if (!email) return setError("Email is required.");
    if (!isValidEmail(email)) return setError("Invalid email format.");
    if (!password) return setError("Password is required.");
    if (password.length < 6) return setError("Password must be at least 6 characters.");
    const user = accounts.find((a) => a.email === email);
    if (!user) return setError("This account does not exist.");
    if (user.password !== password) return setError("Wrong password.");
    setSuccess("Sign in successful!");
  };

  // 註冊1
  const handleEnrol = (e) => {
    if (e) e.preventDefault();
    setEnrolError("");
    setSuccess("");
    if (!enrolEmail) return setEnrolError("Email is required.");
    if (!isValidEmail(enrolEmail)) return setEnrolError("Invalid email format.");
    if (accounts.find((a) => a.email === enrolEmail))
      return setEnrolError("This email is already registered.");
    setEnrolled(true);
    setStep2(true);
  };

  // 註冊2
  const handleCreateAccount = (e) => {
    if (e) e.preventDefault();
    setStep2Error("");
    if (!name.trim()) return setStep2Error("Name is required.");
    if (!role) return setStep2Error("Please select your role.");
    if (!newPassword || newPassword.length < 6)
      return setStep2Error("Password must be at least 6 characters.");
    if (newPassword !== confirm)
      return setStep2Error("Passwords do not match.");
    // 存帳號
    setAccounts([...accounts, { email: enrolEmail, password: newPassword, name, role }]);
    setEnrolInfo({ name, role, email: enrolEmail }); // 存到enrolInfo
    setStep2(false);
    setName(""); setRole(""); setNewPassword(""); setConfirm("");
  };

  // 註冊完成畫面（顯示正確資料，版型同上）
  if (enrolled && !step2 && enrolInfo) {
    return (
      <div className="min-h-screen w-screen bg-[#f0f0ff] flex flex-col">
        <div className="w-full flex flex-col items-center">
          {/* 藍色 title */}
          <div className="w-full bg-[#aab4f8] text-center py-[12px] border-b border-[#888] shadow-sm">
            <span className="text-black font-bold tracking-widest italic" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
              CODE DANCE
            </span>
          </div>
          <div style={{ height: "80px" }}></div>
          {/* Tell us about you */}
          <div
            className="w-full max-w-[900px] mx-auto bg-[#aab4f8] py-[48px] px-[48px] flex items-center justify-center"
            style={{
              fontFamily: "'Comic Sans MS', cursive",
              borderRadius: "24px"
            }}
          >
            <span className="text-3xl text-black font-semibold">enrol successful!</span>
          </div>
          <div style={{ height: "40px" }}></div>
          {/* 杏仁色底顯示資訊 */}
          <div
            className="w-full max-w-[900px] mx-auto bg-[#fef4dd] px-[48px] pt-[64px] pb-[96px] shadow"
            style={{
              fontFamily: "'Comic Sans MS', cursive",
              borderRadius: "24px"
            }}
          >
            <div className="text-2xl font-bold mb-[24px] text-center text-black">Welcome!</div>
            <div className="w-[92%] mx-auto text-lg mb-[8px] pl-[32px]"><b>Name:</b> {enrolInfo.name}</div>
            <div className="w-[92%] mx-auto text-lg mb-[8px] pl-[32px]"><b>Email:</b> {enrolInfo.email}</div>
            <div className="w-[92%] mx-auto text-lg mb-[8px] pl-[32px]"><b>Role:</b> {enrolInfo.role}</div>
            <button
              className="mt-[32px] px-[32px] py-[8px] rounded bg-[#aab4f8] text-black font-bold border border-black mx-auto block"
              onClick={() => { setEnrolled(false); setEnrolInfo(null); setEnrolEmail(""); }}
            >
              back to sign in
            </button>
          </div>
        </div>
      </div>
    );
  }

  // 註冊第二步表單
  if (enrolled && step2) {
    return (
      <div className="min-h-screen w-screen bg-[#f0f0ff] flex flex-col">
        <div className="w-full flex flex-col items-center">
          {/* title */}
          <div className="w-full bg-[#aab4f8] text-center py-[12px] border-b border-[#888] shadow-sm">
            <span className="text-black font-bold tracking-widest italic" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
              CODE DANCE
            </span>
          </div>
          <div style={{ height: "80px" }}></div>
          {/* welcome bar (Tell us...) */}
          <div
            className="w-full max-w-[900px] mx-auto bg-[#aab4f8] py-[48px] px-[48px] flex items-center justify-center"
            style={{
              fontFamily: "'Comic Sans MS', cursive",
              borderRadius: "24px"
            }}
          >
            <span className="text-3xl text-black font-semibold">TELL US ABOUT YOU</span>
          </div>
          <div style={{ height: "40px" }}></div>
          {/* 杏仁色卡片 */}
          <form
            className="w-full max-w-[900px] mx-auto bg-[#fef4dd] px-[48px] pt-[64px] pb-[96px] shadow"
            style={{
              fontFamily: "'Comic Sans MS', cursive",
              borderRadius: "24px"
            }}
            onSubmit={handleCreateAccount}
          >
            <div className="text-2xl font-semibold mb-[32px] text-center text-black">Create Your Account</div>
            <div className="w-full flex flex-col gap-[24px]">
              <div style={{ height: "5px" }}></div>
              <label className="w-[92%] mx-auto block text-base font-semibold text-black mb-[4px]" htmlFor="email-input">
                NAME:
              </label>
              <input
                type="text"
                placeholder="Name"
                className="w-[92%] mx-auto px-[16px] py-[12px] border border-black rounded text-lg block"
                value={name}
                onChange={e => setName(e.target.value)}
                required
              />
              <div style={{ height: "10px" }}></div>
              <label className="w-[92%] mx-auto block text-base font-semibold text-black mb-[4px]" htmlFor="email-input">
                EMAIL:
              </label>
              <input
                type="email"
                placeholder="Email"
                className="w-[92%] mx-auto px-[16px] py-[12px] border border-black rounded text-lg block bg-gray-100"
                value={enrolEmail}
                readOnly
              />
              <div style={{ height: "10px" }}></div>
              <label className="w-[92%] mx-auto block text-base font-semibold text-black mb-[4px]" htmlFor="email-input">
                PASSWORD:
              </label>
              <input
                type="password"
                placeholder="Password"
                className="w-[92%] mx-auto px-[16px] py-[12px] border border-black rounded text-lg block"
                value={newPassword}
                onChange={e => setNewPassword(e.target.value)}
                required
              />
              <div style={{ height: "10px" }}></div>
              <input
                type="password"
                placeholder="Confirm Password"
                className="w-[92%] mx-auto px-[16px] py-[12px] border border-black rounded text-lg block"
                value={confirm}
                onChange={e => setConfirm(e.target.value)}
                required
              />
              <div style={{ height: "10px" }}></div>
              {/* role 單選 */}
              <div className="w-[92%] mx-auto text-lg">
                <div className="font-semibold mb-[8px]">Your Role:</div>
                <div className="flex flex-col gap-[8px] pl-[12px]">
                  <label>
                    <input type="radio" name="role" value="BUILDING MANAGER"
                      checked={role === "BUILDING MANAGER"}
                      onChange={e => setRole(e.target.value)} />
                    <span className="ml-[8px]">BUILDING MANAGER</span>
                  </label>
                  <label>
                    <input type="radio" name="role" value="STAFF"
                      checked={role === "STAFF"}
                      onChange={e => setRole(e.target.value)} />
                    <span className="ml-[8px]">STAFF</span>
                  </label>
                  <label>
                    <input type="radio" name="role" value="STUDENT"
                      checked={role === "STUDENT"}
                      onChange={e => setRole(e.target.value)} />
                    <span className="ml-[8px]">STUDENT</span>
                  </label>
                </div>
              </div>
              {step2Error && <div className="text-red-500 w-[92%] mx-auto">{step2Error}</div>}
              <button
                type="submit"
                className="w-[92%] mx-auto bg-[#aab4f8] text-black font-bold py-[12px] rounded-xl border border-black hover:bg-[#90a3f8] transition block mb-[40px] text-lg"
              >
                CREATE ACCOUNT
              </button>
              <div style={{ height: "20px" }}></div>
            </div>
          </form>
        </div>
      </div>
    );
  }

  // 登入／Enrol主頁面
  return (
    <div className="min-h-screen w-screen bg-[#f0f0ff] flex flex-col">
      <div className="w-full flex flex-col items-center">
        {/* Header：滿版 */}
        <div className="w-full bg-[#aab4f8] text-center py-[12px] border-b border-[#888] shadow-sm">
          <span className="text-black font-bold tracking-widest italic" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
            CODE DANCE
          </span>
        </div>
        <div style={{ height: "80px" }}></div>
        {/* Welcome bar */}
        <div
          className="w-full max-w-[900px] mx-auto bg-[#aab4f8] py-[128px] px-[128px] sm:max-w-full sm:px-[16px] sm:py-[40px] flex items-center justify-center"
          style={{
            fontFamily: "'Comic Sans MS', cursive",
            borderRadius: "24px"
          }}
        >
          <span className="text-3xl sm:text-lg text-black font-semibold">Welcome to CODE DANCE</span>
        </div>
        <div style={{ height: "40px" }}></div>
        {/* Sign in 卡片 */}
        <div
          className="w-full max-w-[900px] mx-auto bg-[#fef4dd] px-[64px] pt-[64px] pb-[96px] sm:max-w-full sm:px-[16px] sm:pt-[40px] sm:pb-[48px] shadow"
          style={{
            fontFamily: "'Comic Sans MS', cursive",
            borderRadius: "24px"
          }}
        >
          <h2 className="text-3xl font-semibold mb-[32px] text-center text-black">Sign in</h2>
          <div className="w-full flex flex-col gap-[24px]">
            <input
              type="email"
              placeholder="Email"
              className="w-[92%] mx-auto px-[16px] py-[12px] border border-black rounded text-lg block"
              value={email}
              onChange={e => setEmail(e.target.value)}
              required
            />
            <input
              type="password"
              placeholder="Password"
              className="w-[92%] mx-auto px-[16px] py-[12px] border border-black rounded text-lg block"
              value={password}
              onChange={e => setPassword(e.target.value)}
              required
            />
            <div style={{ height: "5px" }}></div>
            <div className="w-[92%] mx-auto flex items-center text-lg text-black pl-[12px]">
              <input type="checkbox" id="remember" className="mr-[8px] accent-indigo-500" />
              <label htmlFor="remember">Remember me</label>
            </div>
            <div style={{ height: "5px" }}></div>
            {error && <div className="text-red-500 w-[92%] mx-auto">{error}</div>}
            <button
              onClick={handleSignIn}
              className="w-[92%] mx-auto bg-[#aab4f8] text-black font-bold py-[12px] rounded-xl border border-black hover:bg-[#90a3f8] transition block mb-[40px] text-lg"
            >
              Sign in
            </button>
          </div>

          <div className="w-full text-center my-[24px] text-black text-lg">or</div>

          <div className="w-full flex flex-col gap-[24px]">
            <input
              type="email"
              placeholder="Email"
              className="w-[92%] mx-auto px-[16px] py-[12px] border border-black rounded text-lg block"
              value={enrolEmail}
              onChange={e => setEnrolEmail(e.target.value)}
              required
            />
            <div style={{ height: "5px" }}></div>
            {enrolError && <div className="text-red-500 w-[92%] mx-auto">{enrolError}</div>}
            <button
              onClick={handleEnrol}
              className="w-[92%] mx-auto bg-[#aab4f8] text-black font-bold py-[12px] rounded-xl border border-black hover:bg-[#90a3f8] transition block mb-[40px] text-lg"
            >
              Enrol
            </button>
          </div>
          {success && <div className="text-green-700 font-bold text-center mt-[24px]">{success}</div>}
          <div style={{ height: "20px" }}></div>
        </div>
      </div>
    </div>
  );
}
