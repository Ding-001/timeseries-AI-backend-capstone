# History Integration Documentation

## Feature Overview

This update completes the frontend-backend integration for chat history API, including:

### Implemented Features

1. **Auto-save chat history** - AskQuestion page automatically saves AI conversations
2. **View history** - History page displays real historical data
3. **Search functionality** - Search keywords in questions and answers
4. **Pagination** - Browse large amounts of history records with pagination
5. **Delete functionality** - Support single delete, batch delete and clear all
6. **Real-time refresh** - Auto refresh data after operations

## New API Endpoints

### Added in `frontend/src/api.js`:

```javascript
// Get chat history with pagination and search
getChatHistoryAPI(page, size, search)

// Create chat history record
createChatHistoryAPI(question, answer)

// Delete single history record
deleteChatHistoryAPI(historyId)

// Batch delete history records
batchDeleteChatHistoryAPI(historyIds)

// Clear all history records
clearAllChatHistoryAPI()
```

## Usage Guide

### 1. Auto-save Feature

When users ask questions and receive AI responses on AskQuestion page, the system automatically saves to history. No manual action required.

**Code location**: `addNewConversation` function in `AskQuestion.jsx`

### 2. View History

Visit History page to view all historical records:
- Display questions, answers (truncated) and creation time
- Support real-time search
- Support pagination browsing

### 3. Search Feature

Enter keywords in History page search box:
- Search scope: question content and answer content
- Real-time search (500ms debounce)
- Backend handles search logic

### 4. Delete Feature

**Single delete**:
1. Check records to delete
2. Click "Delete Selected" button

**Batch delete**:
1. Check multiple records
2. Click "Delete Selected" button

**Clear all**:
1. Click "Clear All" button
2. Confirm operation

## Testing

Test script provided in `test-history-api.js`:

```javascript
// Run in browser console
testHistoryAPI()           // Test all basic functions
testSearchAPI('keyword')   // Test search function
testBatchDeleteAPI([1,2])  // Test batch delete
```

## Backend API Endpoints

All APIs use `/api/v1/history` prefix:

- `GET /api/v1/history/` - Get history records (with pagination and search)
- `POST /api/v1/history/` - Create history record
- `DELETE /api/v1/history/{id}` - Delete single record
- `DELETE /api/v1/history/batch` - Batch delete
- `DELETE /api/v1/history/clear-all?confirm=true` - Clear all

## Permission Notes

- All history APIs require user login
- Users can only access their own history records
- Delete operations verify record ownership

## Data Structure

### History record item:
```javascript
{
  id: 1,
  question: "User question",
  answer: "AI response",
  short_answer: "Short answer (optional)",
  created_at: "2024-01-15T10:30:00Z"
}
```

### Pagination response:
```javascript
{
  items: [...], // History records array
  total: 100,   // Total record count
  page: 1,      // Current page
  size: 20,     // Page size
  total_pages: 5 // Total pages
}
```

## Important Notes

1. **Upload file history** - Backend lacks API for user upload file list, Upload history section still uses mock data
2. **Performance considerations** - Use pagination for large amounts of history records
3. **Error handling** - All API calls include error handling and user-friendly error messages
4. **Data consistency** - Auto refresh list after delete operations to ensure data consistency

## Future Improvements

1. Add backend API for upload file history
2. Support export history records
3. Support advanced filtering for history (by date, model, etc.)
4. Add detailed view for history records
5. Support bookmarking important conversations
