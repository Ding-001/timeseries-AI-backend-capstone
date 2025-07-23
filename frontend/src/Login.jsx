import { useState, useEffect } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { useUser } from "./UserContext";
import { FiMoon, FiSun } from "react-icons/fi";
import { loginAPI, registerAPI, testConnection, getToken, getRememberedEmail, setRememberedEmail, removeRememberedEmail, getCurrentUserAPI } from "./api";

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { accounts, login, addAccount, findAccount, isDarkMode, toggleTheme } = useUser();
  
  // 登入狀態
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [enrolEmail, setEnrolEmail] = useState("");
  const [error, setError] = useState("");
  const [enrolError, setEnrolError] = useState("");
  const [success, setSuccess] = useState("");
  const [enrolled, setEnrolled] = useState(false);
  const [useBackendAuth, setUseBackendAuth] = useState(true);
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

  // 检查是否因为未授权访问而被重定向
  useEffect(() => {
    if (location.state?.from?.pathname && location.state.from.pathname !== '/') {
      setError(`Please login to access ${location.state.from.pathname}`);
    }
  }, [location.state]);

  // 检查是否已有保存的登录token
  useEffect(() => {
    const token = getToken();
    if (token) {
      // 如果有保存的token，获取用户信息并跳转
      const checkExistingLogin = async () => {
        try {
          const userInfo = await getCurrentUserAPI();
          login(userInfo);
          navigate("/upload");
        } catch (error) {
          console.error("Failed to get user info with existing token:", error);
          // Token可能已失效，停留在登录页面
        }
      };
      checkExistingLogin();
    }
  }, [navigate, login]);

  // 加载记住的邮箱
  useEffect(() => {
    const rememberedEmail = getRememberedEmail();
    if (rememberedEmail) {
      setEmail(rememberedEmail);
      setRememberMe(true); // 如果有记住的邮箱，则勾选记住我
    }
  }, []);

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
      
      // 获取当前用户信息
      const userInfo = await getCurrentUserAPI();
      
      // 设置用户信息到 UserContext
      login(userInfo);
      
      // 处理记住邮箱功能
      if (rememberMe) {
        setRememberedEmail(email); // 记住邮箱
      } else {
        removeRememberedEmail(); // 不记住时清除之前保存的邮箱
      }
      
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

  // 统一的登录处理
  const handleSignIn = (e) => {
    handleBackendSignIn(e);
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

  // 註冊2 - 连接后端API
  const handleCreateAccount = async (e) => {
    if (e) e.preventDefault();
    setStep2Error("");
    setLoading(true);
    
    try {
      if (!name.trim()) {
        setStep2Error("Name is required.");
        return;
      }
      if (!role) {
        setStep2Error("Please select your role.");
        return;
      }
      if (!newPassword || newPassword.length < 8) {
        setStep2Error("Password must be at least 8 characters.");
        return;
      }
      if (newPassword !== confirm) {
        setStep2Error("Passwords do not match.");
        return;
      }

      // 检查后端连接
      const isConnected = await testConnection();
      if (!isConnected) {
        setStep2Error("Unable to connect to backend server, please check if backend is running");
        return;
      }

      // 映射角色到後端權限系統
      const isSuperuser = role === "BUILDING MANAGER"; // 只有建築管理員是超級用戶
      
      // 調用後端註冊API，傳送映射後的權限
      await registerAPI(enrolEmail, newPassword, name, isSuperuser);
      
      // 同時保存到本地（用於本地登錄功能）
      const newAccount = { email: enrolEmail, password: newPassword, name, role };
      addAccount(newAccount);
      
      setEnrolInfo({ name, role, email: enrolEmail }); // 存到enrolInfo
      setStep2(false);
      setName(""); setRole(""); setNewPassword(""); setConfirm("");
      
    } catch (err) {
      console.error("Registration error:", err);
      setStep2Error(`Registration failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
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
                disabled={loading}
                className="w-[85%] mx-auto text-black dark:text-gray-100 font-bold py-[12px] rounded-xl border border-black dark:border-gray-400 transition block mb-[20px] text-lg disabled:opacity-50 disabled:cursor-not-allowed"
                style={{ 
                  backgroundColor: isDarkMode ? '#374151' : '#aab4f8',
                  '&:hover': { backgroundColor: isDarkMode ? '#4b5563' : '#90a3f8' }
                }}
              >
                {loading ? "Creating account..." : "CREATE ACCOUNT"}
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
              onChange={e => {
                setEmail(e.target.value);
                // 如果用户修改了邮箱，检查是否与记住的邮箱一致
                const rememberedEmail = getRememberedEmail();
                if (rememberedEmail && e.target.value === rememberedEmail) {
                  setRememberMe(true);
                } else if (rememberedEmail && e.target.value !== rememberedEmail) {
                  setRememberMe(false);
                }
              }}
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
            
            {/* 后端登录提示 */}
            <div className="w-[82%] mx-auto mb-4">
              <div className="mt-2 text-sm text-gray-600 dark:text-gray-400 text-center">
                Use Backend Database Account to Login (Default Account: admin@example.com / secret)
              </div>
            </div>
            <div style={{ height: "5px" }}></div>
            <div className="w-[82%] mx-auto pl-[12px]">
              <div className="flex items-center text-lg text-black dark:text-gray-100">
                <input 
                  type="checkbox" 
                  id="remember" 
                  className="mr-[8px] accent-indigo-500 dark:accent-blue-400" 
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                />
              <label htmlFor="remember">Remember me</label>
              </div>
            </div>
            <div style={{ height: "5px" }}></div>
            {error && <div className="text-red-500 dark:text-red-400 w-[82%] mx-auto">{error}</div>}
            <button
              onClick={handleSignIn}
              disabled={loading}
              className="w-[85%] mx-auto text-black dark:text-gray-100 font-bold py-[12px] rounded-xl border border-black dark:border-gray-400 transition block mb-[40px] text-lg disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ 
                backgroundColor: isDarkMode ? '#374151' : '#aab4f8'
              }}
              onMouseEnter={(e) => !loading && (e.target.style.backgroundColor = isDarkMode ? '#4b5563' : '#90a3f8')}
              onMouseLeave={(e) => !loading && (e.target.style.backgroundColor = isDarkMode ? '#374151' : '#aab4f8')}
            >
              {loading ? "Connecting to backend..." : "Sign in"}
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
              className="w-[85%] mx-auto text-black dark:text-gray-100 font-bold py-[12px] rounded-xl border border-black dark:border-gray-400 transition block mb-[40px] text-lg"
              style={{ 
                backgroundColor: isDarkMode ? '#374151' : '#aab4f8'
              }}
              onMouseEnter={(e) => e.target.style.backgroundColor = isDarkMode ? '#4b5563' : '#90a3f8'}
              onMouseLeave={(e) => e.target.style.backgroundColor = isDarkMode ? '#374151' : '#aab4f8'}
            >
              Enrol
            </button>
          </div>
          {success && <div className="text-green-600 dark:text-green-400 font-bold text-center mt-[24px]">{success}</div>}
          <div style={{ height: "20px" }}></div>
        </div>
      </div>
    </div>
  );
}
