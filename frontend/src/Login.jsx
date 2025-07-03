import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useUser } from "./UserContext";
import { FiMoon, FiSun } from "react-icons/fi";
import { loginAPI, testConnection } from "./api";

export default function Login() {
  const navigate = useNavigate();
  const { accounts, login, addAccount, findAccount, isDarkMode, toggleTheme } = useUser();
  
  // 登入狀態
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [enrolEmail, setEnrolEmail] = useState("");
  const [error, setError] = useState("");
  const [enrolError, setEnrolError] = useState("");
  const [success, setSuccess] = useState("");
  const [enrolled, setEnrolled] = useState(false);
  const [useBackendAuth, setUseBackendAuth] = useState(false);
  const [loading, setLoading] = useState(false);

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

  // 后端登录
  const handleBackendSignIn = async (e) => {
    if (e) e.preventDefault();
    setError("");
    setSuccess("");
    setLoading(true);

    try {
      if (!email) {
        setError("Email is required.");
        return;
      }
      if (!isValidEmail(email)) {
        setError("Invalid email format.");
        return;
      }
      if (!password) {
        setError("Password is required.");
        return;
      }

      // 检查后端连接
      const isConnected = await testConnection();
      if (!isConnected) {
        setError("Unable to connect to backend server, please check if backend is running");
        return;
      }

      // 调用后端登录API
      await loginAPI(email, password);
      
      setSuccess("Backend login successful!");
      
      // 登入成功後跳轉到 Upload 頁面
      setTimeout(() => {
        navigate("/upload");
      }, 1000);
      
    } catch (err) {
      console.error("Login error:", err);
      setError(`Login failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  // 本地登入
  const handleLocalSignIn = (e) => {
    if (e) e.preventDefault();
    setError("");
    setSuccess("");
    if (!email) return setError("Email is required.");
    if (!isValidEmail(email)) return setError("Invalid email format.");
    if (!password) return setError("Password is required.");
    if (password.length < 6) return setError("Password must be at least 6 characters.");
    const user = findAccount(email);
    if (!user) return setError("This account does not exist.");
    if (user.password !== password) return setError("Wrong password.");
    
    // 設定當前登入用戶
    login(user);
    setSuccess("Local login successful!");
    
    // 登入成功後跳轉到 Upload 頁面
    setTimeout(() => {
      navigate("/upload");
    }, 1000); // 延遲1秒讓用戶看到成功訊息
  };

  // 统一的登录处理
  const handleSignIn = (e) => {
    if (useBackendAuth) {
      handleBackendSignIn(e);
    } else {
      handleLocalSignIn(e);
    }
  };

  // 註冊1
  const handleEnrol = (e) => {
    if (e) e.preventDefault();
    setEnrolError("");
    setSuccess("");
    if (!enrolEmail) return setEnrolError("Email is required.");
    if (!isValidEmail(enrolEmail)) return setEnrolError("Invalid email format.");
    if (findAccount(enrolEmail))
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
    const newAccount = { email: enrolEmail, password: newPassword, name, role };
    addAccount(newAccount);
    setEnrolInfo({ name, role, email: enrolEmail }); // 存到enrolInfo
    setStep2(false);
    setName(""); setRole(""); setNewPassword(""); setConfirm("");
  };

  // 註冊完成畫面（顯示正確資料，版型同上）
  if (enrolled && !step2 && enrolInfo) {
    return (
      <div 
        className="min-h-screen w-screen flex flex-col"
        style={{ backgroundColor: isDarkMode ? '#111827' : '#f0f0ff' }}
      >
        <div className="w-full flex flex-col items-center">
          {/* 藍色 title */}
          <div 
            className="w-full py-[24px] border-b border-[#888] dark:border-gray-600 shadow-sm relative"
            style={{ backgroundColor: isDarkMode ? '#1f2937' : '#aab4f8' }}
          >
            {/* 主题切换按钮 */}
            <button
              onClick={toggleTheme}
              className="absolute left-4 top-1/2 transform -translate-y-1/2 p-2 rounded-full hover:bg-black hover:bg-opacity-10 dark:hover:bg-white dark:hover:bg-opacity-10 transition text-black dark:text-gray-100"
              title={isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            >
              {isDarkMode ? <FiSun size={20} /> : <FiMoon size={20} />}
            </button>
            <div className="text-center">
              <span className="text-black dark:text-gray-100 font-bold tracking-widest italic text-[28px]" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
                CODE DANCE
              </span>
            </div>
          </div>
          <div style={{ height: "80px" }}></div>
          {/* Tell us about you */}
          <div
            className="w-full max-w-[900px] mx-auto py-16 px-12 flex items-center justify-center"
            style={{
              backgroundColor: isDarkMode ? '#374151' : '#aab4f8',
              fontFamily: "'Comic Sans MS', cursive",
              borderRadius: "24px"
            }}
          >
            <span className="text-3xl text-black dark:text-gray-100 font-semibold">enrol successful!</span>
          </div>
          <div style={{ height: "40px" }}></div>
          {/* 杏仁色底顯示資訊 */}
          <div
            className="w-full max-w-[900px] mx-auto px-12 pt-16 pb-24 shadow border border-yellow-200 dark:border-gray-700"
            style={{
              backgroundColor: isDarkMode ? '#1f2937' : '#fef4dd',
              fontFamily: "'Comic Sans MS', cursive",
              borderRadius: "24px"
            }}
          >
            <div className="text-2xl font-bold mb-6 text-center text-black dark:text-gray-100">Welcome!</div>
            <div className="w-[92%] mx-auto text-lg mb-[8px] pl-[32px] text-black dark:text-gray-100"><b>Name:</b> {enrolInfo.name}</div>
            <div className="w-[92%] mx-auto text-lg mb-[8px] pl-[32px] text-black dark:text-gray-100"><b>Email:</b> {enrolInfo.email}</div>
            <div className="w-[92%] mx-auto text-lg mb-[8px] pl-[32px] text-black dark:text-gray-100"><b>Role:</b> {enrolInfo.role}</div>
            <button
              className="mt-[32px] px-[32px] py-[8px] rounded text-black dark:text-gray-100 font-bold border border-black dark:border-gray-400 mx-auto block transition"
              style={{ 
                backgroundColor: isDarkMode ? '#374151' : '#aab4f8',
                '&:hover': { backgroundColor: isDarkMode ? '#4b5563' : '#90a3f8' }
              }}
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
      <div 
        className="min-h-screen w-screen flex flex-col"
        style={{ backgroundColor: isDarkMode ? '#111827' : '#f0f0ff' }}
      >
        <div className="w-full flex flex-col items-center">
          {/* title */}
          <div 
            className="w-full py-[20px] border-b border-[#888] dark:border-gray-600 shadow-sm relative"
            style={{ backgroundColor: isDarkMode ? '#1f2937' : '#aab4f8' }}
          >
            {/* 主题切换按钮 */}
            <button
              onClick={toggleTheme}
              className="absolute left-4 top-1/2 transform -translate-y-1/2 p-2 rounded-full hover:bg-black hover:bg-opacity-10 dark:hover:bg-white dark:hover:bg-opacity-10 transition text-black dark:text-gray-100"
              title={isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            >
              {isDarkMode ? <FiSun size={20} /> : <FiMoon size={20} />}
            </button>
            <div className="text-center">
              <span className="text-black dark:text-gray-100 font-bold tracking-widest italic text-[22px]" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
                CODE DANCE
              </span>
            </div>
          </div>
          <div style={{ height: "80px" }}></div>
          {/* welcome bar (Tell us...) */}
          <div
            className="w-full max-w-[900px] mx-auto py-[14px] px-12 flex items-center justify-center"
            style={{
              backgroundColor: isDarkMode ? '#374151' : '#aab4f8',
              fontFamily: "'Comic Sans MS', cursive",
              borderRadius: "24px"
            }}
          >
            <span className="text-[20px] text-black dark:text-gray-100 font-semibold">TELL US ABOUT YOU</span>
          </div>
          <div style={{ height: "40px" }}></div>
          {/* 杏仁色卡片 */}
          <form
            className="w-full max-w-[900px] mx-auto px-12 pt-16 pb-24 shadow border border-yellow-200 dark:border-gray-700"
            style={{
              backgroundColor: isDarkMode ? '#1f2937' : '#fef4dd',
              fontFamily: "'Comic Sans MS', cursive",
              borderRadius: "24px"
            }}
            onSubmit={handleCreateAccount}
          >
            <div className="text-2xl font-semibold mb-8 text-center text-black dark:text-gray-100">Create Your Account</div>
            <div className="w-full flex flex-col gap-[24px]">
              <div style={{ height: "5px" }}></div>
              <label className="w-[82%] mx-auto block text-base font-semibold text-black dark:text-gray-100 mb-[4px]" htmlFor="email-input">
                NAME:
              </label>
              <input
                type="text"
                placeholder="Name"
                className="w-[82%] mx-auto px-[16px] py-[12px] border border-black dark:border-gray-400 text-lg block bg-white dark:bg-gray-700 text-black dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400"
                value={name}
                onChange={e => setName(e.target.value)}
                style={{ borderRadius: '15px' }}
                required
              />
              <div style={{ height: "10px" }}></div>
              <label className="w-[82%] mx-auto block text-base font-semibold text-black dark:text-gray-100 mb-[4px]" htmlFor="email-input">
                EMAIL:
              </label>
              <input
                type="email"
                placeholder="Email"
                className="w-[82%] mx-auto px-[16px] py-[12px] border border-black dark:border-gray-400 text-lg block bg-gray-100 dark:bg-gray-600 text-black dark:text-gray-100"
                value={enrolEmail}
                style={{ borderRadius: '15px' }}
                readOnly
              />
              <div style={{ height: "10px" }}></div>
              <label className="w-[82%] mx-auto block text-base font-semibold text-black dark:text-gray-100 mb-[4px]" htmlFor="email-input">
                PASSWORD:
              </label>
              <div className="w-full">
                <input
                  type="password"
                  placeholder="Password"
                  className="w-[82%] mx-auto px-[16px] py-[12px] border border-black dark:border-gray-400 text-lg block bg-white dark:bg-gray-700 text-black dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400"
                  value={newPassword}
                  onChange={e => setNewPassword(e.target.value)}
                  style={{ borderRadius: '15px 15px 0 0' }}
                  required
                />
                <input
                  type="password"
                  placeholder="Confirm Password"
                  className="w-[82%] mx-auto px-[16px] py-[12px] border border-black dark:border-gray-400 text-lg block bg-white dark:bg-gray-700 text-black dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400"
                  value={confirm}
                  onChange={e => setConfirm(e.target.value)}
                  style={{ borderRadius: '0 0 15px 15px' }}
                  required
                />
              </div>
              <div style={{ height: "10px" }}></div>
              {/* role 單選 */}
              <div className="w-[82%] mx-auto text-lg text-black dark:text-gray-100">
                <div className="font-semibold mb-[8px]">Your Role:</div>
                <div className="flex flex-col gap-[8px] pl-[12px]">
                  <label className="text-black dark:text-gray-100">
                    <input type="radio" name="role" value="BUILDING MANAGER"
                      checked={role === "BUILDING MANAGER"}
                      onChange={e => setRole(e.target.value)}
                      className="accent-indigo-500 dark:accent-blue-400" />
                    <span className="ml-[8px]">BUILDING MANAGER</span>
                  </label>
                  <label className="text-black dark:text-gray-100">
                    <input type="radio" name="role" value="STAFF"
                      checked={role === "STAFF"}
                      onChange={e => setRole(e.target.value)}
                      className="accent-indigo-500 dark:accent-blue-400" />
                    <span className="ml-[8px]">STAFF</span>
                  </label>
                  <label className="text-black dark:text-gray-100">
                    <input type="radio" name="role" value="STUDENT"
                      checked={role === "STUDENT"}
                      onChange={e => setRole(e.target.value)}
                      className="accent-indigo-500 dark:accent-blue-400" />
                    <span className="ml-[8px]">STUDENT</span>
                  </label>
                </div>
              </div>
              {step2Error && <div className="text-red-500 dark:text-red-400 w-[82%] mx-auto">{step2Error}</div>}
              <button
                type="submit"
                className="w-[85%] mx-auto text-black dark:text-gray-100 font-bold py-[12px] rounded-xl border border-black dark:border-gray-400 transition block mb-[20px] text-lg"
                style={{ 
                  backgroundColor: isDarkMode ? '#374151' : '#aab4f8',
                  '&:hover': { backgroundColor: isDarkMode ? '#4b5563' : '#90a3f8' }
                }}
              >
                CREATE ACCOUNT
              </button>
              
              {/* 返回登录界面按钮 */}
              <button
                type="button"
                onClick={() => {
                  setEnrolled(false);
                  setStep2(false);
                  setEnrolEmail("");
                  setName("");
                  setRole("");
                  setNewPassword("");
                  setConfirm("");
                  setStep2Error("");
                  setSuccess("");
                }}
                                 className="w-[85%] mx-auto text-black dark:text-gray-100 font-bold py-[12px] rounded-xl border border-gray-500 dark:border-gray-400 transition block mb-[40px] text-lg bg-gray-200 dark:bg-gray-600 hover:bg-gray-300 dark:hover:bg-gray-500"
              >
                Back to Login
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
    <div 
      className="min-h-screen w-screen flex flex-col"
      style={{ backgroundColor: isDarkMode ? '#111827' : '#f0f0ff' }}
    >
              <div className="w-full flex flex-col items-center">
          {/* Header：滿版 */}
          <div 
            className="w-full py-[20px] border-b border-[#888] dark:border-gray-600 shadow-sm relative"
            style={{ backgroundColor: isDarkMode ? '#1f2937' : '#aab4f8' }}
          >
            {/* 主题切换按钮 */}
            <button
              onClick={toggleTheme}
              className="absolute left-4 top-1/2 transform -translate-y-1/2 p-2 rounded-full hover:bg-black hover:bg-opacity-10 dark:hover:bg-white dark:hover:bg-opacity-10 transition text-black dark:text-gray-100"
              title={isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            >
              {isDarkMode ? <FiSun size={20} /> : <FiMoon size={20} />}
            </button>
            <div className="text-center">
              <span className="text-black dark:text-gray-100 font-bold tracking-widest italic text-[22px]" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
                CODE DANCE
              </span>
            </div>
          </div>
        <div style={{ height: "80px" }}></div>
        {/* Welcome bar */}
        <div
          className="w-full max-w-[900px] mx-auto py-[14px] px-32 sm:max-w-full sm:px-4 sm:py-16 flex items-center justify-center"
          style={{
            backgroundColor: isDarkMode ? '#374151' : '#aab4f8',
            fontFamily: "'Comic Sans MS', cursive",
            borderRadius: "24px"
          }}
        >
          <span className="text-[20px] sm:text-lg text-black dark:text-gray-100 font-semibold">Welcome to CODE DANCE</span>
        </div>
        <div style={{ height: "40px" }}></div>
        {/* Sign in 卡片 */}
        <div
          className="w-full max-w-[900px] mx-auto px-16 pt-16 pb-24 sm:max-w-full sm:px-4 sm:pt-10 sm:pb-12 shadow border border-yellow-200 dark:border-gray-700"
          style={{
            backgroundColor: isDarkMode ? '#1f2937' : '#fef4dd',
            fontFamily: "'Comic Sans MS', cursive",
            borderRadius: "24px"
          }}
        >
          <h2 className="text-3xl font-semibold mb-8 text-center text-black dark:text-gray-100">Sign in</h2>
          <div className="w-full flex flex-col gap-6">
            <input
              type="email"
              placeholder="Email"
              className="w-[82%] mx-auto px-[16px] py-[12px] border border-black dark:border-gray-400 text-lg block bg-white dark:bg-gray-700 text-black dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400"
              value={email}
              onChange={e => setEmail(e.target.value)}
              style={{ borderRadius: '15px 15px 0 0' }}
              required
            />
            <input
              type="password"
              placeholder="Password"
              className="w-[82%] mx-auto px-[16px] py-[12px] border border-black dark:border-gray-400 text-lg block bg-white dark:bg-gray-700 text-black dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400"
              value={password}
              onChange={e => setPassword(e.target.value)}
              style={{ borderRadius: '0 0 15px 15px' }}
              required
            />
            
            {/* 认证方式选择 */}
            <div className="w-[82%] mx-auto mb-4">
              <div className="font-semibold mb-2 text-black dark:text-gray-100">认证方式:</div>
              <div className="flex gap-4">
                <label className="flex items-center cursor-pointer">
                  <input
                    type="radio"
                    name="authType"
                    checked={!useBackendAuth}
                    onChange={() => setUseBackendAuth(false)}
                    className="accent-indigo-500 dark:accent-blue-400"
                  />
                  <span className="ml-2 text-black dark:text-gray-100">本地账户</span>
                </label>
                <label className="flex items-center cursor-pointer">
                  <input
                    type="radio"
                    name="authType"
                    checked={useBackendAuth}
                    onChange={() => setUseBackendAuth(true)}
                    className="accent-indigo-500 dark:accent-blue-400"
                  />
                  <span className="ml-2 text-black dark:text-gray-100">后端API</span>
                </label>
              </div>
              {useBackendAuth && (
                <div className="mt-2 text-sm text-gray-600 dark:text-gray-400">
                  使用后端数据库账户登录 (默认账户: admin@example.com / secret)
                </div>
              )}
            </div>
            <div style={{ height: "5px" }}></div>
            <div className="w-[82%] mx-auto flex items-center text-lg text-black dark:text-gray-100 pl-[12px]">
              <input type="checkbox" id="remember" className="mr-[8px] accent-indigo-500 dark:accent-blue-400" />
              <label htmlFor="remember">Remember me</label>
            </div>
            <div style={{ height: "5px" }}></div>
            {error && <div className="text-red-500 dark:text-red-400 w-[82%] mx-auto">{error}</div>}
            <button
              onClick={handleSignIn}
              disabled={loading}
              className="w-[85%] mx-auto text-black dark:text-gray-100 font-bold py-[12px] rounded-xl border border-black dark:border-gray-400 transition block mb-[20px] text-lg disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ 
                backgroundColor: isDarkMode ? '#374151' : '#aab4f8'
              }}
              onMouseEnter={(e) => !loading && (e.target.style.backgroundColor = isDarkMode ? '#4b5563' : '#90a3f8')}
              onMouseLeave={(e) => !loading && (e.target.style.backgroundColor = isDarkMode ? '#374151' : '#aab4f8')}
            >
              {loading ? (useBackendAuth ? "Connecting to backend..." : "Signing in...") : "Sign in"}
            </button>
            
            {/* fake登录按钮 - 直接跳转到ask页面 */}
            <button
              onClick={() => navigate("/ask")}
              className="w-[85%] mx-auto text-white font-bold py-[12px] rounded-xl border-2 border-green-500 dark:border-green-400 transition block mb-[40px] text-lg bg-green-500 dark:bg-green-600 hover:bg-green-600 dark:hover:bg-green-700"
            >
              Fake Login (Demo)
            </button>
          </div>

          <div className="w-full text-center my-6 text-black dark:text-gray-100 text-lg">or</div>

          <div className="w-full flex flex-col gap-6">
            <input
              type="email"
              placeholder="Email"
              className="w-[82%] mx-auto px-[16px] py-[12px] border border-black dark:border-gray-400 text-lg block bg-white dark:bg-gray-700 text-black dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400"
              value={enrolEmail}
              onChange={e => setEnrolEmail(e.target.value)}
              style={{ borderRadius: '15px' }}
              required
            />
            <div style={{ height: "5px" }}></div>
            {enrolError && <div className="text-red-500 dark:text-red-400 w-[82%] mx-auto">{enrolError}</div>}
            <button
              onClick={handleEnrol}
              className="w-[85%] mx-auto text-black dark:text-gray-100 font-bold py-[12px] rounded-xl border border-black dark:border-gray-400 transition block mb-[20px] text-lg"
              style={{ 
                backgroundColor: isDarkMode ? '#374151' : '#aab4f8'
              }}
              onMouseEnter={(e) => e.target.style.backgroundColor = isDarkMode ? '#4b5563' : '#90a3f8'}
              onMouseLeave={(e) => e.target.style.backgroundColor = isDarkMode ? '#374151' : '#aab4f8'}
            >
              Enrol
            </button>
            
            {/* fake注册按钮 - 直接跳转到注册页面 */}
            <button
              onClick={() => {
                setEnrolEmail("demo@example.com");
                setEnrolled(true);
                setStep2(true);
                setEnrolError("");
                setSuccess("");
              }}
              className="w-[85%] mx-auto text-white font-bold py-[12px] rounded-xl border-2 border-blue-500 dark:border-blue-400 transition block mb-[40px] text-lg bg-blue-500 dark:bg-blue-600 hover:bg-blue-600 dark:hover:bg-blue-700"
            >
              Fake Register (Demo)
            </button>
          </div>
          {success && <div className="text-green-600 dark:text-green-400 font-bold text-center mt-[24px]">{success}</div>}
          <div style={{ height: "20px" }}></div>
        </div>
      </div>
    </div>
  );
}
