// 测试历史记录API接口的脚本
// 在浏览器控制台中运行此脚本来测试API功能

import { 
  getChatHistoryAPI, 
  createChatHistoryAPI, 
  deleteChatHistoryAPI, 
  batchDeleteChatHistoryAPI, 
  clearAllChatHistoryAPI 
} from './api.js';

// 测试历史记录API的函数
window.testHistoryAPI = async () => {
  console.log('Testing History API...');
  
  try {
    // 1. 测试获取历史记录
    console.log('📚 Testing getChatHistoryAPI...');
    const historyResponse = await getChatHistoryAPI(1, 10);
    console.log('History response:', historyResponse);
    
    // 2. 测试创建历史记录
    console.log('📝 Testing createChatHistoryAPI...');
    const createResponse = await createChatHistoryAPI(
      'Test question: What is the weather like?',
      'Test answer: The weather is sunny today with a temperature of 25°C.'
    );
    console.log('Create response:', createResponse);
    
    // 3. 重新获取历史记录，验证创建成功
    console.log('Re-fetching history to verify creation...');
    const updatedHistory = await getChatHistoryAPI(1, 10);
    console.log('Updated history:', updatedHistory);
    
    // 4. 测试删除单条记录（如果有记录的话）
    if (updatedHistory.items && updatedHistory.items.length > 0) {
      const firstRecordId = updatedHistory.items[0].id;
      console.log(`Testing deleteChatHistoryAPI with ID: ${firstRecordId}...`);
      
      const deleteResponse = await deleteChatHistoryAPI(firstRecordId);
      console.log('Delete response:', deleteResponse);
      
      // 验证删除成功
      console.log('Re-fetching history to verify deletion...');
      const afterDeleteHistory = await getChatHistoryAPI(1, 10);
      console.log('History after deletion:', afterDeleteHistory);
    }
    
    console.log('All History API tests completed successfully!');
    
  } catch (error) {
    console.error('History API test failed:', error);
    
    if (error.message.includes('401')) {
      console.log('💡 Tip: Make sure you are logged in first!');
    } else if (error.message.includes('404')) {
      console.log('💡 Tip: The endpoint might not be available or configured correctly.');
    } else if (error.message.includes('500')) {
      console.log('💡 Tip: There might be a server error. Check the backend logs.');
    }
  }
};

// 测试搜索功能
window.testSearchAPI = async (searchTerm = 'test') => {
  console.log(`🔍 Testing search functionality with term: "${searchTerm}"`);
  
  try {
    const searchResponse = await getChatHistoryAPI(1, 20, searchTerm);
    console.log('Search response:', searchResponse);
  } catch (error) {
    console.error('Search test failed:', error);
  }
};

// 测试批量删除功能（谨慎使用）
window.testBatchDeleteAPI = async (historyIds) => {
  if (!historyIds || !Array.isArray(historyIds) || historyIds.length === 0) {
    console.log('Please provide an array of history IDs to delete');
    return;
  }
  
  console.log(`Testing batch delete with IDs: ${historyIds.join(', ')}`);
  
  try {
    const batchDeleteResponse = await batchDeleteChatHistoryAPI(historyIds);
    console.log('Batch delete response:', batchDeleteResponse);
  } catch (error) {
    console.error('Batch delete test failed:', error);
  }
};

console.log(`
History API Test Suite Loaded!

Available test functions:
- testHistoryAPI()           // Test all basic CRUD operations
- testSearchAPI('keyword')   // Test search functionality
- testBatchDeleteAPI([1,2])  // Test batch delete (provide array of IDs)

Example usage:
  testHistoryAPI()
  testSearchAPI('weather')
  testBatchDeleteAPI([1, 2, 3])

Warning: Some tests will create and delete actual data!
    Make sure you're testing in a development environment.
`);

export { testHistoryAPI, testSearchAPI, testBatchDeleteAPI };
