import { useState, useEffect, useMemo } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { useUser } from "./UserContext";
import { FiMoon, FiSun } from "react-icons/fi";
import { loginAPI, registerAPI, testConnection, getToken, getRememberedEmail, setRememberedEmail, removeRememberedEmail, getCurrentUserAPI } from "./api";
import Copyright from "./Copyright";

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { accounts, login, addAccount, findAccount, isDarkMode, toggleTheme } = useUser();
  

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


  const [step2, setStep2] = useState(false);
  const [name, setName] = useState("");
  const [role, setRole] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [step2Error, setStep2Error] = useState("");

  const [enrolInfo, setEnrolInfo] = useState(null);


  const [showSplash, setShowSplash] = useState(true);
  const [animationPhase, setAnimationPhase] = useState(0);


  useEffect(() => {
    const timers = [
      setTimeout(() => setAnimationPhase(1), 200),
      setTimeout(() => setAnimationPhase(2), 800),
      setTimeout(() => setAnimationPhase(3), 1800),
      setTimeout(() => setAnimationPhase(4), 2500),
      setTimeout(() => setShowSplash(false), 3000),
    ];
    
    return () => timers.forEach(clearTimeout);
  }, []);


  const starPositions = useMemo(() => 
    Array.from({ length: 30 }, (_, i) => ({
      left: Math.random() * 100,
      top: Math.random() * 100,
      delay: Math.random() * 3,
      opacity: Math.random() * 0.8 + 0.2,
    })), []
  );

  const generateStars = () => {
    return starPositions.map((star, i) => (
      <div
        key={i}
        className="splash-star"
        style={{
          left: `${star.left}%`,
          top: `${star.top}%`,
          animationDelay: `${star.delay}s`,
          opacity: star.opacity,
        }}
      />
    ));
  };

  // 生成隧道環 - 減少數量並使用 useMemo
  const tunnelRings = useMemo(() => 
    Array.from({ length: 8 }, (_, i) => ({
      size: (i + 1) * 100,
      borderColor: `rgba(6, 182, 212, ${0.8 - i * 0.1})`,
      boxShadow: `0 0 ${20 - i * 2}px rgba(6, 182, 212, ${0.6 - i * 0.07})`,
      delay: i * 0.1,
    })), []
  );

  const generateTunnelRings = () => {
    return tunnelRings.map((ring, i) => (
      <div
        key={i}
        className="splash-tunnel-ring"
        style={{
          width: `${ring.size}px`,
          height: `${ring.size}px`,
          borderColor: ring.borderColor,
          boxShadow: ring.boxShadow,
          animationDelay: `${ring.delay}s`,
          animationDuration: "2s",
          opacity: animationPhase >= 1 ? 1 : 0,
        }}
      />
    ));
  };

  // 生成光線 - 減少數量並使用 useMemo
  const lightRays = useMemo(() => 
    Array.from({ length: 6 }, (_, i) => ({
      rotation: i * 60,
      delay: i * 0.2,
    })), []
  );

  const generateLightRays = () => {
    return lightRays.map((ray, i) => (
      <div
        key={i}
        className="splash-light-ray"
        style={{
          transform: `rotate(${ray.rotation}deg)`,
          animationDelay: `${ray.delay}s`,
          opacity: animationPhase >= 1 ? 1 : 0,
        }}
      />
    ));
  };

  // 生成粒子 - 減少數量並使用 useMemo
  const particlePositions = useMemo(() => 
    Array.from({ length: 15 }, (_, i) => ({
      left: Math.random() * 100,
      top: Math.random() * 100,
      delay: Math.random() * 3,
      duration: 2 + Math.random() * 2,
    })), []
  );

  const generateParticles = () => {
    if (animationPhase < 2) return null;
    return particlePositions.map((particle, i) => (
      <div
        key={i}
        className="splash-particle"
        style={{
          left: `${particle.left}%`,
          top: `${particle.top}%`,
          animationDelay: `${particle.delay}s`,
          animationDuration: `${particle.duration}s`,
        }}
      />
    ));
  };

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
          
          // 如果后端没有返回email，尝试从记住的邮箱中获取
          const rememberedEmail = getRememberedEmail();
          const enhancedUserInfo = {
            ...userInfo,
            email: userInfo.email || rememberedEmail || "Email not available"
          };
          
          login(enhancedUserInfo);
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
      
      // 确保用户信息包含email（如果后端没有返回email，使用登录时的email）
      const enhancedUserInfo = {
        ...userInfo,
        email: userInfo.email || email // 如果后端没有返回email，使用登录表单中的email
      };
      
      // 设置用户信息到 UserContext
      login(enhancedUserInfo);
      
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
      <div className={`min-h-screen w-screen flex flex-col relative ${showSplash ? 'with-splash' : ''} app-background`}>
        {/* 啟動畫面 */}
        {showSplash && (
          <div className="splash-screen" style={{ backgroundColor: 'black', zIndex: 99999 }}>
            {/* 星空背景 */}
            <div className="splash-stars">
              {generateStars()}
            </div>

            {/* 隧道容器 */}
            <div className="splash-tunnel-container">
              {/* 隧道環 */}
              {generateTunnelRings()}

              {/* 光線效果 */}
              {generateLightRays()}

              {/* 中心發光點 */}
              <div 
                className="splash-center-glow"
                style={{
                  opacity: animationPhase >= 1 ? 1 : 0,
                }}
              />

              {/* Building Sensor Data Analysis System 文字 */}
              <div 
                className="splash-text-container"
                style={{
                  opacity: animationPhase >= 2 ? 1 : 0,
                  transform: animationPhase >= 4 ? 'scale(0.5)' : 'scale(1)',
                  transition: 'all 1s ease-in-out',
                }}
              >
                <div className="splash-text-code">CODE</div>
                <div 
                  className="splash-text-dance"
                  style={{
                    opacity: animationPhase >= 3 ? 1 : 0,
                    transform: animationPhase >= 3 ? 'translateY(0)' : 'translateY(32px)',
                    transition: 'all 0.5s ease-out',
                  }}
                >
                  DANCE
                </div>

                {/* 文字發光效果 */}
                <div className="splash-text-glow">
                  <div className="splash-text-code">CODE</div>
                  <div 
                    className="splash-text-dance"
                    style={{
                      opacity: animationPhase >= 3 ? 0.3 : 0,
                    }}
                  >
                    DANCE
                  </div>
                </div>
              </div>

              {/* 粒子效果 */}
              <div className="splash-particles">
                {generateParticles()}
              </div>

              {/* 進度指示器 */}
              <div className="splash-progress">
                <div className="splash-progress-bar">
                  <div 
                    className="splash-progress-fill"
                    style={{ width: `${(animationPhase / 4) * 100}%` }}
                  />
                </div>
                <div className="splash-progress-text">loading...</div>
              </div>
            </div>
          </div>
        )}
        
        {/* 科技感背景覆蓋層 - 淡入動畫 */}
        <div className="absolute inset-0 tech-bg-blur login-fade-in"></div>
        
        <div className="relative z-10 w-full flex flex-col items-center">
          {/* 科技感標題欄 - 從上方滑入 */}
          <div className="w-full py-[24px] border-b border-tech-cyan-400/30 shadow-lg relative tech-glass-card login-slide-down">
            {/* 主题切换按钮 */}
            <button
              onClick={toggleTheme}
              className="absolute left-4 top-1/2 transform -translate-y-1/2 p-2 rounded-full hover:bg-tech-cyan-400/20 transition-all duration-300 text-tech-cyan-400 hover:text-tech-cyan-300 tech-glow"
              title={isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            >
              {isDarkMode ? <FiSun size={20} /> : <FiMoon size={20} />}
            </button>
            <div className="text-center">
              <span className="tech-title font-bold tracking-widest text-[28px] tech-float" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>
                Building Sensor Data Analysis System
              </span>
            </div>
          </div>
          
          <div style={{ height: "80px" }}></div>
          
          {/* 成功提示卡片 - 縮放動畫 */}
          <div className="w-full max-w-[900px] mx-auto py-16 px-12 flex items-center justify-center tech-glass-card tech-glow rounded-3xl mb-10 login-zoom-in login-glow-pulse">
                          <span className="text-3xl text-tech-cyan-400 font-semibold tech-pulse" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>
              enrol successful!
            </span>
          </div>
          
          {/* 用戶資訊卡片 - 從下方滑入 */}
          <div className="w-full max-w-[900px] mx-auto px-12 pt-16 pb-24 tech-glass-card tech-border rounded-3xl shadow-tech-card login-slide-up">
            <div className="text-2xl font-bold mb-6 text-center text-tech-cyan-400 tech-title">Welcome!</div>
            <div className="w-[92%] mx-auto text-lg mb-[8px] pl-[32px] text-white/90">
              <b className="text-tech-cyan-400">Name:</b> {enrolInfo.name}
            </div>
            <div className="w-[92%] mx-auto text-lg mb-[8px] pl-[32px] text-white/90">
              <b className="text-tech-cyan-400">Email:</b> {enrolInfo.email}
            </div>
            <div className="w-[92%] mx-auto text-lg mb-[8px] pl-[32px] text-white/90">
              <b className="text-tech-cyan-400">Role:</b> {enrolInfo.role}
            </div>
            <button
              className="mt-[32px] px-[32px] py-[8px] rounded-xl tech-button mx-auto block"
              style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
              onClick={() => { setEnrolled(false); setEnrolInfo(null); setEnrolEmail(""); }}
            >
              back to sign in
            </button>
          </div>
        </div>
        <Copyright />
      </div>
    );
  }

  // 註冊第二步表單
  if (enrolled && step2) {
    return (
      <div className={`min-h-screen w-screen flex flex-col relative ${showSplash ? 'with-splash' : ''} app-background`}>
        {/* 啟動畫面 */}
        {showSplash && (
          <div className="splash-screen" style={{ backgroundColor: 'black', zIndex: 99999 }}>
            {/* 星空背景 */}
            <div className="splash-stars">
              {generateStars()}
            </div>

            {/* 隧道容器 */}
            <div className="splash-tunnel-container">
              {/* 隧道環 */}
              {generateTunnelRings()}

              {/* 光線效果 */}
              {generateLightRays()}

              {/* 中心發光點 */}
              <div 
                className="splash-center-glow"
                style={{
                  opacity: animationPhase >= 1 ? 1 : 0,
                }}
              />

              {/* Building Sensor Data Analysis System 文字 */}
              <div 
                className="splash-text-container"
                style={{
                  opacity: animationPhase >= 2 ? 1 : 0,
                  transform: animationPhase >= 4 ? 'scale(0.5)' : 'scale(1)',
                  transition: 'all 1s ease-in-out',
                }}
              >
                <div className="splash-text-code">CODE</div>
                <div 
                  className="splash-text-dance"
                  style={{
                    opacity: animationPhase >= 3 ? 1 : 0,
                    transform: animationPhase >= 3 ? 'translateY(0)' : 'translateY(32px)',
                    transition: 'all 0.5s ease-out',
                  }}
                >
                  DANCE
                </div>

                {/* 文字發光效果 */}
                <div className="splash-text-glow">
                  <div className="splash-text-code">CODE</div>
                  <div 
                    className="splash-text-dance"
                    style={{
                      opacity: animationPhase >= 3 ? 0.3 : 0,
                    }}
                  >
                    DANCE
                  </div>
                </div>
              </div>

              {/* 粒子效果 */}
              <div className="splash-particles">
                {generateParticles()}
              </div>

              {/* 進度指示器 */}
              <div className="splash-progress">
                <div className="splash-progress-bar">
                  <div 
                    className="splash-progress-fill"
                    style={{ width: `${(animationPhase / 4) * 100}%` }}
                  />
                </div>
                <div className="splash-progress-text">loading...</div>
              </div>
            </div>
          </div>
        )}
        
        {/* 科技感背景覆蓋層 - 淡入動畫 */}
        <div className="absolute inset-0 tech-bg-blur login-fade-in"></div>
        
        {/* 固定的 Header */}
        <div className="w-full py-[20px] border-b border-tech-cyan-400/30 shadow-lg tech-glass-card login-slide-down fixed top-0 left-0 z-20">
          {/* 主题切换按钮 */}
          <button
            onClick={toggleTheme}
            className="absolute left-4 top-1/2 transform -translate-y-1/2 p-2 rounded-full hover:bg-tech-cyan-400/20 transition-all duration-300 text-tech-cyan-400 hover:text-tech-cyan-300 tech-glow"
            title={isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
          >
            {isDarkMode ? <FiSun size={20} /> : <FiMoon size={20} />}
          </button>
          <div className="text-center">
            <span className="tech-title font-bold tracking-widest text-[22px] tech-float" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>
              Building Sensor Data Analysis System
            </span>
          </div>
        </div>
        
        {/* 内容区域 - 添加顶部内边距以避免被固定 header 遮挡 */}
        <div className="relative z-10 w-full flex flex-col items-center pt-[80px]">
          
          {/* 歡迎條 - 縮放動畫 */}
          <div className="w-full max-w-[900px] mx-auto py-[14px] px-12 flex items-center justify-center tech-glass-card tech-glow rounded-3xl mb-16 login-zoom-in login-glow-pulse">
            <span className="text-[20px] text-tech-cyan-400 font-semibold tech-pulse" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>
              TELL US ABOUT YOU
            </span>
          </div>
          
          {/* 註冊表單 - 從下方滑入 */}
          <form
            className="w-full max-w-[900px] mx-auto px-12 pt-24 pb-24 tech-glass-card tech-border rounded-3xl shadow-tech-card login-slide-up"
            onSubmit={handleCreateAccount}
          >
            <h2 className="text-3xl font-semibold mb-8 text-center text-tech-cyan-400 tech-title" style={{ marginTop: '20px' }}>Create Your Account</h2>
            <div className="w-full flex flex-col gap-[24px]">
              <div style={{ height: "5px" }}></div>
              <label className="w-[82%] mx-auto block text-base font-semibold text-tech-cyan-400 mb-[4px]" htmlFor="name-input">
                NAME:
              </label>
              <input
                id="name-input"
                type="text"
                placeholder="Name"
                className="w-[82%] mx-auto px-[16px] py-[12px] text-lg block tech-input rounded-2xl text-white/90 placeholder-white/50"
                value={name}
                onChange={e => setName(e.target.value)}
                required
              />
              <div style={{ height: "10px" }}></div>
              <label className="w-[82%] mx-auto block text-base font-semibold text-tech-cyan-400 mb-[4px]" htmlFor="email-input">
                EMAIL:
              </label>
              <input
                id="email-input"
                type="email"
                placeholder="Email"
                className="w-[82%] mx-auto px-[16px] py-[12px] text-lg block tech-input rounded-2xl text-white/90 placeholder-white/50 opacity-70"
                value={enrolEmail}
                readOnly
              />
              <div style={{ height: "10px" }}></div>
              <label className="w-[82%] mx-auto block text-base font-semibold text-tech-cyan-400 mb-[4px]" htmlFor="password-input">
                PASSWORD:
              </label>
              <div className="w-full">
                <input
                  id="password-input"
                  type="password"
                  placeholder="Password"
                  className="w-[82%] mx-auto px-[16px] py-[12px] text-lg block tech-input text-white/90 placeholder-white/50"
                  value={newPassword}
                  onChange={e => setNewPassword(e.target.value)}
                  required
                />
                <input
                  type="password"
                  placeholder="Confirm Password"
                  className="w-[82%] mx-auto px-[16px] py-[12px] text-lg block tech-input text-white/90 placeholder-white/50"
                  value={confirm}
                  onChange={e => setConfirm(e.target.value)}
                  required
                />
              </div>
              <div className="h-[10px]"></div>
              {/* role 單選 */}
              <div className="w-[82%] mx-auto text-lg text-white/90">
                <div className="font-semibold mb-[8px] text-tech-cyan-400">Your Role:</div>
                <div className="flex flex-col gap-[8px] pl-[12px]">
                  <label className="text-white/90 hover:text-tech-cyan-400 transition-colors cursor-pointer">
                    <input type="radio" name="role" value="BUILDING MANAGER"
                      checked={role === "BUILDING MANAGER"}
                      onChange={e => setRole(e.target.value)}
                      className="accent-tech-cyan-400 mr-[8px]" />
                    <span>BUILDING MANAGER</span>
                  </label>
                  <label className="text-white/90 hover:text-tech-cyan-400 transition-colors cursor-pointer">
                    <input type="radio" name="role" value="STAFF"
                      checked={role === "STAFF"}
                      onChange={e => setRole(e.target.value)}
                      className="accent-tech-cyan-400 mr-[8px]" />
                    <span>STAFF</span>
                  </label>
                  <label className="text-white/90 hover:text-tech-cyan-400 transition-colors cursor-pointer">
                    <input type="radio" name="role" value="STUDENT"
                      checked={role === "STUDENT"}
                      onChange={e => setRole(e.target.value)}
                      className="accent-tech-cyan-400 mr-[8px]" />
                    <span>STUDENT</span>
                  </label>
                </div>
              </div>
              {step2Error && <div className="text-red-400 w-[82%] mx-auto tech-glow">{step2Error}</div>}
              <button
                type="submit"
                disabled={loading}
                className="w-[85%] mx-auto tech-button py-[12px] rounded-xl mb-[20px] text-lg disabled:opacity-50 disabled:cursor-not-allowed"
                style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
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
                className="w-[85%] mx-auto py-[12px] rounded-xl mb-[40px] text-lg tech-glass-card hover:bg-tech-cyan-400/20 transition-all duration-300 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
              >
                Back to Login
              </button>
              <div className="h-[20px]"></div>
            </div>
          </form>
        </div>
        <Copyright />
      </div>
    );
  }

  // 登入／Enrol主頁面
  return (
    <div className={`min-h-screen w-screen flex flex-col relative ${showSplash ? 'with-splash' : ''} app-background`}>
      {/* 啟動畫面 */}
      {showSplash && (
        <div className="splash-screen" style={{ backgroundColor: 'black', zIndex: 99999 }}>
          {/* 星空背景 */}
          <div className="splash-stars">
            {generateStars()}
          </div>

          {/* 隧道容器 */}
          <div className="splash-tunnel-container">
            {/* 隧道環 */}
            {generateTunnelRings()}

            {/* 光線效果 */}
            {generateLightRays()}

            {/* 中心發光點 */}
            <div 
              className="splash-center-glow"
              style={{
                opacity: animationPhase >= 1 ? 1 : 0,
              }}
            />

            {/* Building Sensor Data Analysis System 文字 */}
            <div 
              className="splash-text-container"
              style={{
                opacity: animationPhase >= 2 ? 1 : 0,
                transform: animationPhase >= 4 ? 'scale(0.5)' : 'scale(1)',
                transition: 'all 1s ease-in-out',
              }}
            >
              <div className="splash-text-code">CODE</div>
              <div 
                className="splash-text-dance"
                style={{
                  opacity: animationPhase >= 3 ? 1 : 0,
                  transform: animationPhase >= 3 ? 'translateY(0)' : 'translateY(32px)',
                  transition: 'all 0.5s ease-out',
                }}
              >
                DANCE
              </div>

              {/* 文字發光效果 */}
              <div className="splash-text-glow">
                <div className="splash-text-code">CODE</div>
                <div 
                  className="splash-text-dance"
                  style={{
                    opacity: animationPhase >= 3 ? 0.3 : 0,
                  }}
                >
                  DANCE
                </div>
              </div>
            </div>

            {/* 粒子效果 */}
            <div className="splash-particles">
              {generateParticles()}
            </div>

            {/* 進度指示器 */}
            <div className="splash-progress">
              <div className="splash-progress-bar">
                <div 
                  className="splash-progress-fill"
                  style={{ width: `${(animationPhase / 4) * 100}%` }}
                />
              </div>
              <div className="splash-progress-text">loading...</div>
            </div>
          </div>
        </div>
      )}
      
      {/* 科技感背景覆蓋層 - 淡入動畫 */}
      <div className="absolute inset-0 tech-bg-blur login-fade-in"></div>
      
      <div className="relative z-10 w-full flex flex-col items-center">
        {/* 科技感標題欄 - 從上方滑入 */}
        <div className="w-full py-[20px] border-b border-tech-cyan-400/30 shadow-lg relative tech-glass-card login-slide-down">
            {/* 主题切换按钮 */}
            <button
              onClick={toggleTheme}
            className="absolute left-4 top-1/2 transform -translate-y-1/2 p-2 rounded-full hover:bg-tech-cyan-400/20 transition-all duration-300 text-tech-cyan-400 hover:text-tech-cyan-300 tech-glow"
              title={isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            >
              {isDarkMode ? <FiSun size={20} /> : <FiMoon size={20} />}
            </button>
            <div className="text-center">
            <span className="tech-title font-bold tracking-widest text-[22px] tech-float" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>
                Building Sensor Data Analysis System
              </span>
            </div>
          </div>
        
        <div style={{ height: "80px" }}></div>
        
                 {/* 歡迎條 - 縮放動畫 */}
         <div className="w-full max-w-[900px] mx-auto py-[14px] px-32 sm:max-w-full sm:px-4 sm:py-16 flex items-center justify-center tech-glass-card tech-glow rounded-3xl mb-10 login-zoom-in login-glow-pulse">
           <span className="text-[20px] sm:text-lg text-tech-cyan-400 font-semibold tech-pulse" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>
             Welcome to Building Sensor Data Analysis System
           </span>
        </div>
        
        {/* 登入卡片 - 從下方滑入 */}
        <div className="w-full max-w-[900px] mx-auto px-16 pt-16 pb-24 sm:max-w-full sm:px-4 sm:pt-10 sm:pb-12 tech-glass-card tech-border rounded-3xl shadow-tech-card login-slide-up">
          <h2 className="text-3xl font-semibold mb-8 text-center text-tech-cyan-400 tech-title">Sign in</h2>
          <div className="w-full flex flex-col gap-6">
            <input
              type="email"
              placeholder="Email"
              className="w-[82%] mx-auto px-[16px] py-[12px] text-lg block tech-input text-white/90 placeholder-white/50"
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
              required
            />
            <input
              type="password"
              placeholder="Password"
              className="w-[82%] mx-auto px-[16px] py-[12px] text-lg block tech-input text-white/90 placeholder-white/50"
              value={password}
              onChange={e => setPassword(e.target.value)}
              required
            />
            
            {/* 后端登录提示 */}
            <div className="w-[82%] mx-auto mb-4">
              <div className="mt-2 text-sm text-white/70 text-center">
                Use Backend Database Account to Login (Default Account: admin@example.com / secret)
              </div>
            </div>
            <div className="h-[5px]"></div>
            <div className="w-[82%] mx-auto pl-[12px]">
              <div className="flex items-center text-lg text-white/90">
                <input 
                  type="checkbox" 
                  id="remember" 
                  className="mr-[8px] accent-tech-cyan-400" 
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                />
                <label htmlFor="remember" className="cursor-pointer hover:text-tech-cyan-400 transition-colors">Remember me</label>
              </div>
            </div>
            <div style={{ height: "5px" }}></div>
            {error && <div className="text-red-400 w-[82%] mx-auto tech-glow">{error}</div>}
            <button
              onClick={handleSignIn}
              disabled={loading}
              className="w-[85%] mx-auto tech-button py-[12px] rounded-xl mb-[40px] text-lg disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
            >
              {loading ? "Connecting to backend..." : "Sign in"}
            </button>
          </div>

          <div className="w-full text-center my-6 text-white/90 text-lg">or</div>

          <div className="w-full flex flex-col gap-6">
            <input
              type="email"
              placeholder="Email"
              className="w-[82%] mx-auto px-[16px] py-[12px] text-lg block tech-input text-white/90 placeholder-white/50 rounded-2xl"
              value={enrolEmail}
              onChange={e => setEnrolEmail(e.target.value)}
              required
            />
            <div style={{ height: "5px" }}></div>
            {enrolError && <div className="text-red-400 w-[82%] mx-auto tech-glow">{enrolError}</div>}
            <button
              onClick={handleEnrol}
              className="w-[85%] mx-auto tech-button py-[12px] rounded-xl mb-[40px] text-lg"
              style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
            >
              Enrol
            </button>
          </div>
          {success && <div className="text-green-400 font-bold text-center mt-[24px] tech-glow">{success}</div>}
          <div style={{ height: "20px" }}></div>
        </div>
      </div>
      <Copyright />
    </div>
  );
}
