import React, { useState, useEffect } from "react";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import { deleteAccountAPI, getCurrentUserAPI, passwordRecoveryAPI, resetPasswordAPI, updateUserInfoAPI, updatePasswordAPI } from "./api";
import { useNavigate } from "react-router-dom";
import Copyright from "./Copyright";

export default function UserSetting() {
  const { currentUser, isDarkMode, logout } = useUser();
  const navigate = useNavigate();
  const [userInfo, setUserInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  
  // 编辑状态
  const [isEditingName, setIsEditingName] = useState(false);
  const [isEditingEmail, setIsEditingEmail] = useState(false);
  const [editName, setEditName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editLoading, setEditLoading] = useState(false);
  const [editError, setEditError] = useState("");
  const [editSuccess, setEditSuccess] = useState("");
  
  // 修改密码状态
  const [showChangePassword, setShowChangePassword] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [changeNewPassword, setChangeNewPassword] = useState("");
  const [changeConfirmPassword, setChangeConfirmPassword] = useState("");
  const [changePasswordLoading, setChangePasswordLoading] = useState(false);
  const [changePasswordError, setChangePasswordError] = useState("");
  const [changePasswordSuccess, setChangePasswordSuccess] = useState("");
  
  // 密码重置相关状态
  const [showPasswordReset, setShowPasswordReset] = useState(false);
  const [resetStep, setResetStep] = useState(1); // 1: 输入邮箱, 2: 输入重置码和新密码
  const [resetEmail, setResetEmail] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [resetLoading, setResetLoading] = useState(false);
  const [resetError, setResetError] = useState("");
  const [resetSuccess, setResetSuccess] = useState("");
  
  // 刪除帳戶相關狀態
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleteLoading, setDeleteLoading] = useState(false);

  // 获取用户信息
  useEffect(() => {
    const fetchUserInfo = async () => {
      try {
        setLoading(true);
        // 尝试重新获取最新的用户信息
        const latestUserInfo = await getCurrentUserAPI();
        
        // 构建用户信息对象
        const info = {
          name: latestUserInfo.full_name || "No name",
          email: latestUserInfo.email || "Email not available",
          role: latestUserInfo.is_superuser ? "Building Manager (Admin)" : "Staff/Student (User)"
        };
        
        setUserInfo(info);
        // 初始化编辑表单的值
        setEditName(info.name || "");
        setEditEmail(info.email || "");
        // 自动填入当前用户邮箱到重置表单
        if (latestUserInfo.email) {
          setResetEmail(latestUserInfo.email);
        }
      } catch (error) {
        console.error("Failed to fetch user info:", error);
        // 如果API调用失败，使用currentUser作为备选
        const fallbackInfo = currentUser ? {
          name: currentUser.full_name || "No name",
          email: currentUser.email || "Email not available",
          role: currentUser.is_superuser ? "Building Manager (Admin)" : "Staff/Student (User)"
        } : {
          name: "Not logged in",
          email: "Email not available",
          role: "No role"
        };
        setUserInfo(fallbackInfo);
        // 初始化编辑表单的值
        setEditName(fallbackInfo.name || "");
        setEditEmail(fallbackInfo.email || "");
        // 使用备选邮箱
        if (currentUser?.email && currentUser.email !== "Email not available") {
          setResetEmail(currentUser.email);
        }
      } finally {
        setLoading(false);
      }
    };

    fetchUserInfo();
  }, [currentUser]);

  // 如果沒有登入用戶，顯示預設資料
  const displayUserInfo = userInfo || {
    name: "Not logged in",
    email: "Email not available",
    role: "No role"
  };

  // 处理更新用户信息
  const handleUpdateUserInfo = async (type) => {
    setEditLoading(true);
    setEditError("");
    setEditSuccess("");

    try {
      const updateData = {};
      if (type === 'name' && editName !== userInfo.name) {
        updateData.full_name = editName;
      } else if (type === 'email' && editEmail !== userInfo.email) {
        updateData.email = editEmail;
      }

      if (Object.keys(updateData).length === 0) {
        setIsEditingName(false);
        setIsEditingEmail(false);
        return;
      }

      const updatedUser = await updateUserInfoAPI(updateData);
      
      // 更新本地状态
      const newInfo = {
        ...userInfo,
        name: updatedUser.full_name || userInfo.name,
        email: updatedUser.email || userInfo.email
      };
      setUserInfo(newInfo);
      setEditSuccess(`${type === 'name' ? 'Name' : 'Email'} updated successfully!`);
      
      // 关闭编辑模式
      if (type === 'name') {
        setIsEditingName(false);
      } else {
        setIsEditingEmail(false);
      }
      
      // 清除成功消息
      setTimeout(() => {
        setEditSuccess("");
      }, 3000);
    } catch (error) {
      setEditError(error.message);
    } finally {
      setEditLoading(false);
    }
  };

  // 处理取消编辑
  const handleCancelEdit = (type) => {
    if (type === 'name') {
      setEditName(userInfo.name || "");
      setIsEditingName(false);
    } else {
      setEditEmail(userInfo.email || "");
      setIsEditingEmail(false);
    }
    setEditError("");
    setEditSuccess("");
  };

  // 处理修改密码
  const handleChangePassword = async (e) => {
    e.preventDefault();
    
    if (!currentPassword) {
      setChangePasswordError("Please enter your current password");
      return;
    }
    
    if (!changeNewPassword) {
      setChangePasswordError("Please enter a new password");
      return;
    }
    
    if (changeNewPassword !== changeConfirmPassword) {
      setChangePasswordError("Passwords do not match");
      return;
    }
    
    if (changeNewPassword.length < 8) {
      setChangePasswordError("Password must be at least 8 characters long");
      return;
    }

    setChangePasswordLoading(true);
    setChangePasswordError("");

    try {
      await updatePasswordAPI(currentPassword, changeNewPassword);
      setChangePasswordSuccess("Password changed successfully!");
      
      // 重置表单
      setTimeout(() => {
        setShowChangePassword(false);
        setCurrentPassword("");
        setChangeNewPassword("");
        setChangeConfirmPassword("");
        setChangePasswordError("");
        setChangePasswordSuccess("");
      }, 2000);
    } catch (error) {
      setChangePasswordError(error.message);
    } finally {
      setChangePasswordLoading(false);
    }
  };

  // 处理密码重置第一步：发送重置邮件
  const handleSendResetEmail = async (e) => {
    e.preventDefault();
    if (!resetEmail) {
      setResetError("Please enter your email address");
      return;
    }

    setResetLoading(true);
    setResetError("");
    setResetSuccess("");

    try {
      await passwordRecoveryAPI(resetEmail);
      setResetSuccess("Password reset email sent! Please check your email for the reset token.");
      setResetStep(2);
    } catch (error) {
      setResetError(`Failed to send reset email: ${error.message}`);
    } finally {
      setResetLoading(false);
    }
  };

  // 处理密码重置第二步：重置密码
  const handleResetPassword = async (e) => {
    e.preventDefault();
    
    if (!resetToken) {
      setResetError("Please enter the reset token from your email");
      return;
    }
    
    if (!newPassword) {
      setResetError("Please enter a new password");
      return;
    }
    
    if (newPassword !== confirmPassword) {
      setResetError("Passwords do not match");
      return;
    }
    
    if (newPassword.length < 6) {
      setResetError("Password must be at least 6 characters long");
      return;
    }

    setResetLoading(true);
    setResetError("");

    try {
      await resetPasswordAPI(resetToken, newPassword);
      setResetSuccess("Password reset successfully! You can now log in with your new password.");
      
      // 重置表单
      setTimeout(() => {
        setShowPasswordReset(false);
        setResetStep(1);
        setResetToken("");
        setNewPassword("");
        setConfirmPassword("");
        setResetError("");
        setResetSuccess("");
      }, 2000);
    } catch (error) {
      setResetError(`Failed to reset password: ${error.message}`);
    } finally {
      setResetLoading(false);
    }
  };

  // 重置密码表单状态
  const resetPasswordForm = () => {
    setShowPasswordReset(false);
    setResetStep(1);
    setResetToken("");
    setNewPassword("");
    setConfirmPassword("");
    setResetError("");
    setResetSuccess("");
  };

  // 處理刪除帳戶
  const handleDeleteAccount = async () => {
    if (!currentUser) {
      alert("Please login first");
      return;
    }

    setDeleteLoading(true);
    try {
      await deleteAccountAPI();
      // 成功刪除帳戶
      logout(); // 登出用戶
      navigate("/login"); // 重定向到登入頁面
      alert("delete account success");
    } catch (error) {
      console.error("delete account failed:", error);
      alert("delete account failed: " + error.message);
    } finally {
      setDeleteLoading(false);
      setShowDeleteConfirm(false);
    }
  };

  return (
    <div className="flex h-screen w-screen relative app-background overflow-hidden">
      {/* 科技感背景覆蓋層 */}
      <div className="absolute inset-0 tech-bg-blur"></div>
      
      <Sidebar />
      <div className="flex-1 flex flex-col relative z-10">
        {/* 科技感標題欄 - 固定在顶部 */}
        <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg tech-glass-card flex-shrink-0">
          <span className="tech-title font-bold tracking-widest text-[22px] tech-float tracking-[0.12em]">
            Building Sensor Data Analysis System
          </span>
        </div>
        
        {/* 可滚动的内容区域 */}
        <div className="flex-1 overflow-y-auto">
          <div className="flex items-center justify-center p-[32px] min-h-full">
            <div className="max-w-[1300px] w-full tech-glass-card tech-border rounded-3xl p-12 shadow-tech-card">
            {/* Account detail section */}
            <div className="mb-[32px] px-[20px]">
              <h2 className="text-[18px] font-semibold mb-[16px] text-tech-cyan-400 tech-title">
                Account detail
              </h2>
              
              {loading ? (
                <div className="text-center py-8">
                  <div className="text-tech-cyan-400">Loading user information...</div>
                </div>
              ) : (
                <>
                  <div className="mb-[16px]">
                    <label className="block text-[14px] mb-[8px] text-tech-cyan-400">Name:</label>
                    <div className="flex gap-[8px] items-center">
                      {isEditingName ? (
                        <>
                          <input 
                            type="text" 
                            value={editName}
                            onChange={(e) => setEditName(e.target.value)}
                            className="flex-1 tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                            placeholder="Enter your name"
                          />
                          <button
                            onClick={() => handleUpdateUserInfo('name')}
                            disabled={editLoading}
                            className="px-[16px] py-[8px] bg-tech-cyan-400 hover:bg-tech-cyan-500 disabled:bg-gray-400 rounded-lg text-[14px] font-medium text-black transition tech-glow hover:shadow-tech-cyan-400/50"
                          >
                            {editLoading ? "Saving..." : "Save"}
                          </button>
                          <button
                            onClick={() => handleCancelEdit('name')}
                            disabled={editLoading}
                            className="px-[16px] py-[8px] tech-glass-card hover:bg-tech-cyan-400/20 rounded-lg text-[14px] transition text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                          >
                            Cancel
                          </button>
                        </>
                      ) : (
                        <>
                          <input 
                            type="text" 
                            value={displayUserInfo.name}
                            readOnly
                            className="flex-1 tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                          />
                          <button
                            onClick={() => setIsEditingName(true)}
                            disabled={!currentUser || displayUserInfo.name === "Not logged in"}
                            className="px-[16px] py-[8px] tech-glass-card hover:bg-tech-cyan-400/20 disabled:bg-gray-400/20 disabled:cursor-not-allowed rounded-lg text-[14px] transition text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                          >
                            Edit
                          </button>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="mb-[16px]">
                    <label className="block text-[14px] mb-[8px] text-tech-cyan-400">Email:</label>
                    <div className="flex gap-[8px] items-center">
                      {isEditingEmail ? (
                        <>
                          <input 
                            type="email" 
                            value={editEmail}
                            onChange={(e) => setEditEmail(e.target.value)}
                            className="flex-1 tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                            placeholder="Enter your email"
                          />
                          <button
                            onClick={() => handleUpdateUserInfo('email')}
                            disabled={editLoading}
                            className="px-[16px] py-[8px] bg-tech-cyan-400 hover:bg-tech-cyan-500 disabled:bg-gray-400 rounded-lg text-[14px] font-medium text-black transition tech-glow hover:shadow-tech-cyan-400/50"
                          >
                            {editLoading ? "Saving..." : "Save"}
                          </button>
                          <button
                            onClick={() => handleCancelEdit('email')}
                            disabled={editLoading}
                            className="px-[16px] py-[8px] tech-glass-card hover:bg-tech-cyan-400/20 rounded-lg text-[14px] transition text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                          >
                            Cancel
                          </button>
                        </>
                      ) : (
                        <>
                          <input 
                            type="email" 
                            value={displayUserInfo.email}
                            readOnly
                            className="flex-1 tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                          />
                          <button
                            onClick={() => setIsEditingEmail(true)}
                            disabled={!currentUser || displayUserInfo.name === "Not logged in" || displayUserInfo.email === "Email not available"}
                            className="px-[16px] py-[8px] tech-glass-card hover:bg-tech-cyan-400/20 disabled:bg-gray-400/20 disabled:cursor-not-allowed rounded-lg text-[14px] transition text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                          >
                            Edit
                          </button>
                        </>
                      )}
                    </div>
                    {displayUserInfo.email === "Email not available" && (
                      <p className="text-xs text-yellow-400 mt-[4px] ml-[4px]">
                        * Email information is not available from the server
                      </p>
                    )}
                  </div>

                  <div className="mb-[16px]">
                    <label className="block text-[14px] mb-[8px] text-tech-cyan-400">Role:</label>
                    <input 
                      type="text" 
                      value={displayUserInfo.role}
                      readOnly
                      className="w-[96%] tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                    />
                    <p className="text-xs text-gray-500 dark:text-gray-400 mt-[4px] ml-[4px]">
                      * Building Manager has admin privileges, Staff and Student have user privileges
                    </p>
                  </div>

                  {/* 显示错误和成功消息 */}
                  {editError && (
                    <div className="px-[4px] py-[8px] text-red-400 text-[14px]">
                      {editError}
                    </div>
                  )}
                  {editSuccess && (
                    <div className="px-[4px] py-[8px] text-green-400 text-[14px]">
                      {editSuccess}
                    </div>
                  )}
                </>
              )}
            </div>
            
            {/* 密码重置区块 */}
            <div className="mb-[32px] px-[20px]">
              <h2 className="text-[18px] font-semibold mb-[16px] text-tech-cyan-400 tech-title">
                Password Management
              </h2>
              <p className="text-[14px] text-white/70 mb-[16px]">
                Manage your password security. You can change your password if you know your current password, 
                or reset it via email if you've forgotten it.
              </p>
              <div className="flex gap-[12px]">
                <button 
                  onClick={() => setShowChangePassword(true)}
                  disabled={!currentUser || displayUserInfo.name === "Not logged in"}
                  className="bg-tech-cyan-400 hover:bg-tech-cyan-500 disabled:bg-gray-400 disabled:cursor-not-allowed px-[24px] py-[8px] rounded-lg text-[14px] font-medium text-black transition tech-glow hover:shadow-tech-cyan-400/50"
                >
                  Change Password
                </button>
                <button 
                  onClick={() => setShowPasswordReset(true)}
                  disabled={!currentUser || displayUserInfo.name === "Not logged in"}
                  className="tech-glass-card hover:bg-tech-cyan-400/20 disabled:bg-gray-400/20 disabled:cursor-not-allowed px-[24px] py-[8px] rounded-lg text-[14px] font-medium transition text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                >
                  Forgot Password?
                </button>
              </div>
            </div>
            
            {/* 刪除帳戶區塊 */}
            <div className="mt-[48px] pt-[32px] border-t border-tech-cyan-400/30 px-[20px] pb-[20px]">
              <h2 className="text-[18px] font-semibold mb-[16px]" style={{ color: '#ef4444' }}>
                Dangerous area
              </h2>
              <p className="text-[14px] text-white/70 mb-[16px]">
                Once you delete your account, all data will be permanently lost and cannot be recovered.
              </p>
              <button 
                onClick={() => setShowDeleteConfirm(true)}
                disabled={!currentUser || displayUserInfo.name === "Not logged in"}
                className="bg-red-500 hover:bg-red-600 disabled:bg-gray-400 disabled:cursor-not-allowed px-[24px] py-[8px] rounded-lg text-[14px] font-medium text-white transition tech-glow hover:shadow-red-500/50"
              >
                Delete my account
              </button>
            </div>
          </div>
        </div>
      </div>
      
      {/* 修改密码对话框 */}
      {showChangePassword && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="tech-glass-card tech-border p-[40px] rounded-xl max-w-[500px] w-[90%] mx-[16px] shadow-tech-card">
            <h3 className="text-[20px] font-bold mb-[16px] text-tech-cyan-400">
              Change Password
            </h3>
            
            <form onSubmit={handleChangePassword}>
              <p className="text-[14px] text-white/70 mb-[24px]">
                Enter your current password and choose a new password. 
                Your new password must be at least 8 characters long.
              </p>
              
              <div className="mb-[16px]">
                <label className="block text-[14px] mb-[8px] text-tech-cyan-400">Current Password:</label>
                <input 
                  type="password" 
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  className="w-full tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                  placeholder="Enter your current password"
                  required
                />
              </div>
              
              <div className="mb-[16px]">
                <label className="block text-[14px] mb-[8px] text-tech-cyan-400">New Password:</label>
                <input 
                  type="password" 
                  value={changeNewPassword}
                  onChange={(e) => setChangeNewPassword(e.target.value)}
                  className="w-full tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                  placeholder="Enter your new password"
                  required
                  minLength={8}
                />
              </div>
              
              <div className="mb-[16px]">
                <label className="block text-[14px] mb-[8px] text-tech-cyan-400">Confirm New Password:</label>
                <input 
                  type="password" 
                  value={changeConfirmPassword}
                  onChange={(e) => setChangeConfirmPassword(e.target.value)}
                  className="w-full tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                  placeholder="Confirm your new password"
                  required
                  minLength={8}
                />
              </div>
              
              {changePasswordError && (
                <div className="text-red-400 text-[14px] mb-[16px]">
                  {changePasswordError}
                </div>
              )}
              
              {changePasswordSuccess && (
                <div className="text-green-400 text-[14px] mb-[16px]">
                  {changePasswordSuccess}
                </div>
              )}
              
              <div className="flex gap-[12px] justify-end">
                <button
                  type="button"
                  onClick={() => {
                    setShowChangePassword(false);
                    setCurrentPassword("");
                    setChangeNewPassword("");
                    setChangeConfirmPassword("");
                    setChangePasswordError("");
                    setChangePasswordSuccess("");
                  }}
                  disabled={changePasswordLoading}
                  className="px-[20px] py-[8px] tech-glass-card hover:bg-tech-cyan-400/20 rounded-lg text-[14px] transition disabled:opacity-50 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                >
                  Cancel
                </button>
                <button 
                  type="submit"
                  disabled={changePasswordLoading}
                  className="px-[20px] py-[8px] bg-tech-cyan-400 hover:bg-tech-cyan-500 rounded-lg text-[14px] text-black transition disabled:opacity-50 disabled:cursor-not-allowed tech-glow hover:shadow-tech-cyan-400/50"
                >
                  {changePasswordLoading ? "Changing..." : "Change Password"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      
      {/* 密码重置对话框 */}
      {showPasswordReset && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="tech-glass-card tech-border p-[40px] rounded-xl max-w-[500px] w-[90%] mx-[16px] shadow-tech-card">
            <h3 className="text-[20px] font-bold mb-[16px] text-tech-cyan-400">
              Reset Password
            </h3>
            
            {resetStep === 1 ? (
                             <form onSubmit={handleSendResetEmail}>
                 <p className="text-[14px] text-white/70 mb-[24px]">
                   Enter your email address and we'll send you a password reset token via email. 
                   Please check your inbox (and spam folder) for the reset instructions.
                 </p>
                
                <div className="mb-[16px]">
                  <label className="block text-[14px] mb-[8px] text-tech-cyan-400">Email:</label>
                  <input 
                    type="email" 
                    value={resetEmail}
                    onChange={(e) => setResetEmail(e.target.value)}
                    className="w-full tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                    placeholder="Enter your email address"
                    required
                  />
                </div>
                
                {resetError && (
                  <div className="text-red-400 text-[14px] mb-[16px]">
                    {resetError}
                  </div>
                )}
                
                {resetSuccess && (
                  <div className="text-green-400 text-[14px] mb-[16px]">
                    {resetSuccess}
                  </div>
                )}
                
                <div className="flex gap-[12px] justify-end">
                  <button
                    type="button"
                    onClick={resetPasswordForm}
                    disabled={resetLoading}
                    className="px-[20px] py-[8px] tech-glass-card hover:bg-tech-cyan-400/20 rounded-lg text-[14px] transition disabled:opacity-50 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                  >
                    Cancel
                  </button>
                  <button 
                    type="submit"
                    disabled={resetLoading}
                    className="px-[20px] py-[8px] bg-tech-cyan-400 hover:bg-tech-cyan-500 rounded-lg text-[14px] text-black transition disabled:opacity-50 disabled:cursor-not-allowed tech-glow hover:shadow-tech-cyan-400/50"
                  >
                    {resetLoading ? "Sending..." : "Send Reset Email"}
                  </button>
                </div>
              </form>
            ) : (
                             <form onSubmit={handleResetPassword}>
                 <p className="text-[14px] text-white/70 mb-[24px]">
                   Enter the reset token from the email we just sent you and set your new password. 
                   The token is usually a long string of characters.
                 </p>
                
                <div className="mb-[16px]">
                  <label className="block text-[14px] mb-[8px] text-tech-cyan-400">Reset Token:</label>
                  <input 
                    type="text" 
                    value={resetToken}
                    onChange={(e) => setResetToken(e.target.value)}
                    className="w-full tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                    placeholder="Enter the token from your email"
                    required
                  />
                </div>
                
                <div className="mb-[16px]">
                  <label className="block text-[14px] mb-[8px] text-tech-cyan-400">New Password:</label>
                  <input 
                    type="password" 
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="w-full tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                    placeholder="Enter your new password"
                    required
                    minLength={6}
                  />
                </div>
                
                <div className="mb-[16px]">
                  <label className="block text-[14px] mb-[8px] text-tech-cyan-400">Confirm Password:</label>
                  <input 
                    type="password" 
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="w-full tech-input px-[12px] py-[8px] text-[14px] text-white/90 bg-transparent rounded-tech"
                    placeholder="Confirm your new password"
                    required
                    minLength={6}
                  />
                </div>
                
                {resetError && (
                  <div className="text-red-400 text-[14px] mb-[16px]">
                    {resetError}
                  </div>
                )}
                
                {resetSuccess && (
                  <div className="text-green-400 text-[14px] mb-[16px]">
                    {resetSuccess}
                  </div>
                )}
                
                <div className="flex gap-[12px] justify-end">
                  <button
                    type="button"
                    onClick={() => setResetStep(1)}
                    disabled={resetLoading}
                    className="px-[20px] py-[8px] tech-glass-card hover:bg-tech-cyan-400/20 rounded-lg text-[14px] transition disabled:opacity-50 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                  >
                    Back
                  </button>
                  <button
                    type="button"
                    onClick={resetPasswordForm}
                    disabled={resetLoading}
                    className="px-[20px] py-[8px] tech-glass-card hover:bg-tech-cyan-400/20 rounded-lg text-[14px] transition disabled:opacity-50 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
                  >
                    Cancel
                  </button>
                  <button 
                    type="submit"
                    disabled={resetLoading}
                    className="px-[20px] py-[8px] bg-tech-cyan-400 hover:bg-tech-cyan-500 rounded-lg text-[14px] text-black transition disabled:opacity-50 disabled:cursor-not-allowed tech-glow hover:shadow-tech-cyan-400/50"
                  >
                    {resetLoading ? "Resetting..." : "Reset Password"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
      
      {/* 刪除確認對話框 */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="tech-glass-card tech-border p-[40px] rounded-xl max-w-[500px] w-[90%] mx-[16px] shadow-tech-card">
            <h3 className="text-[20px] font-bold mb-[16px] text-red-400" >
              Confirm delete account
            </h3>
            <p className="text-[14px] text-white/90 mb-[24px] leading-relaxed">
              Are you sure you want to delete your account? This operation is <strong>irreversible</strong>, and all related data will be permanently lost.
            </p>
            <p className="text-[14px] text-white/70 mb-[24px]">
              This includes:
              <br />• Personal information
              <br />• Account settings
              <br />• All associated data
            </p>
            <div className="flex gap-[12px] justify-end">
              <button
                onClick={() => setShowDeleteConfirm(false)}
                disabled={deleteLoading}
                className="px-[20px] py-[8px] tech-glass-card hover:bg-tech-cyan-400/20 rounded-lg text-[14px] transition disabled:opacity-50 text-white/90 hover:text-tech-cyan-400 border border-tech-cyan-400/30"
              >
                Cancel
              </button>
              <button 
                onClick={handleDeleteAccount}
                disabled={deleteLoading}
                className="px-[20px] py-[8px] bg-red-500 hover:bg-red-600 rounded-lg text-[14px] text-white transition disabled:opacity-50 disabled:cursor-not-allowed tech-glow hover:shadow-red-500/50"
              >
                {deleteLoading ? "Deleting..." : "Confirm delete"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
    <Copyright />
    </div>
  );
}
