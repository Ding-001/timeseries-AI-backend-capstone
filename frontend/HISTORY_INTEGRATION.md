# 历史记录功能对接文档

## 🎯 功能概述

本次更新完成了前端与后端历史记录API的完整对接，包括：

### ✅ 已实现的功能

1. **自动保存聊天历史** - AskQuestion页面现在会自动保存每次AI对话
2. **查看历史记录** - History页面显示真实的历史数据
3. **搜索功能** - 支持在问题和答案中搜索关键词
4. **分页显示** - 支持分页浏览大量历史记录
5. **删除功能** - 支持单条删除、批量删除和清空所有记录
6. **实时刷新** - 操作后自动刷新数据

## 🔧 新增的API接口

### 在 `frontend/src/api.js` 中新增：

```javascript
// 获取聊天历史记录（支持分页和搜索）
getChatHistoryAPI(page, size, search)

// 创建聊天历史记录
createChatHistoryAPI(question, answer)

// 删除单条历史记录
deleteChatHistoryAPI(historyId)

// 批量删除历史记录
batchDeleteChatHistoryAPI(historyIds)

// 清空所有历史记录
clearAllChatHistoryAPI()
```

## 📝 使用说明

### 1. 自动保存功能

当用户在AskQuestion页面提问并获得AI回答后，系统会自动保存到历史记录中。无需手动操作。

**代码位置**: `AskQuestion.jsx` 的 `addNewConversation` 函数

### 2. 查看历史记录

访问History页面即可查看所有历史记录：
- 显示问题、答案（截断显示）和创建时间
- 支持实时搜索
- 支持分页浏览

### 3. 搜索功能

在History页面的搜索框中输入关键词：
- 搜索范围：问题内容和答案内容
- 实时搜索（500ms防抖）
- 后端处理搜索逻辑

### 4. 删除功能

**单条删除**：
1. 勾选要删除的记录
2. 点击"Delete Selected"按钮

**批量删除**：
1. 勾选多条记录
2. 点击"Delete Selected"按钮

**清空所有**：
1. 点击"Clear All"按钮
2. 确认操作

## 🧪 测试说明

提供了测试脚本 `test-history-api.js`：

```javascript
// 在浏览器控制台中运行
testHistoryAPI()           // 测试所有基本功能
testSearchAPI('keyword')   // 测试搜索功能
testBatchDeleteAPI([1,2])  // 测试批量删除
```

## 🔗 后端API端点

所有API都使用 `/api/v1/history` 前缀：

- `GET /api/v1/history/` - 获取历史记录（支持分页和搜索）
- `POST /api/v1/history/` - 创建历史记录
- `DELETE /api/v1/history/{id}` - 删除单条记录
- `DELETE /api/v1/history/batch` - 批量删除
- `DELETE /api/v1/history/clear-all?confirm=true` - 清空所有

## 🛡️ 权限说明

- 所有历史记录API都需要用户登录
- 用户只能访问自己的历史记录
- 删除操作会验证记录所有权

## 📊 数据结构

### 历史记录项：
```javascript
{
  id: 1,
  question: "用户提出的问题",
  answer: "AI的回答",
  short_answer: "简短回答（可选）",
  created_at: "2024-01-15T10:30:00Z"
}
```

### 分页响应：
```javascript
{
  items: [...], // 历史记录数组
  total: 100,   // 总记录数
  page: 1,      // 当前页
  size: 20,     // 每页大小
  total_pages: 5 // 总页数
}
```

## ⚠️ 注意事项

1. **上传文件历史** - 目前后端缺少获取用户上传文件列表的API，Upload history部分仍使用模拟数据
2. **性能考虑** - 大量历史记录时建议使用分页功能
3. **错误处理** - 所有API调用都包含错误处理和用户友好的错误提示
4. **数据一致性** - 删除操作后会自动刷新列表确保数据一致性

## 🔄 未来改进

1. 添加上传文件历史的后端API
2. 支持导出历史记录
3. 支持历史记录的高级过滤（按日期、模型等）
4. 添加历史记录的详细查看功能
5. 支持收藏重要的对话记录
