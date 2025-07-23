import React, { useRef, useState, useEffect } from "react";
import Papa from "papaparse";
import * as XLSX from 'xlsx';
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import { uploadSensorData, testConnection, getToken } from "./api";

// Required fields for building sensor data (supporting both naming conventions)
const REQUIRED_FIELDS = [
  { alternatives: ["BuildingId", "BuildingIdentifier"], name: "Building ID" },
  { alternatives: ["SpaceId", "SpaceIdentifier"], name: "Space ID" },
  { alternatives: ["Level"], name: "Level" },
  { alternatives: ["Timeslot"], name: "Timeslot" }
];

export default function UploadData() {
  const fileInput = useRef(null);
  const [preview, setPreview] = useState([]);
  const [headers, setHeaders] = useState([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [parsingStatus, setParsingStatus] = useState("");
  const { isDarkMode, setFileId } = useUser(); // 获取setFileId

  // 检查后端连接状态
  useEffect(() => {
    const checkConnection = async () => {
      const connected = await testConnection();
      setIsConnected(connected);
    };
    checkConnection();
  }, []);

  // 解析文件（支持 CSV 和 Excel）- 使用 Web Worker
  const parseFile = (file) => {
    return new Promise((resolve, reject) => {
      console.log('开始解析文件:', file.name, '大小:', file.size);
      
      // 尝试使用 Web Worker
      try {
        const worker = new Worker('/excel-worker.js');
        
        // 设置超时
        const timeout = setTimeout(() => {
          console.log('文件解析超时');
          worker.terminate();
          reject(new Error('文件解析超时，请检查文件格式'));
        }, 120000); // 增加到2分钟超时
        
        worker.onmessage = (e) => {
          console.log('Worker 返回消息:', e.data);
          clearTimeout(timeout);
          worker.terminate();
          
          if (e.data.error) {
            reject(new Error(e.data.error));
          } else {
            resolve({
              headers: e.data.headers,
              data: e.data.data
            });
          }
        };
        
        worker.onerror = (error) => {
          console.error('Worker 错误:', error);
          clearTimeout(timeout);
          worker.terminate();
          reject(new Error(`Worker 错误: ${error.message}`));
        };
        
        // 发送文件到 Worker
        const fileType = file.name.endsWith('.csv') ? 'csv' : 'excel';
        console.log('发送文件到 Worker, 类型:', fileType);
        worker.postMessage({ file, type: fileType });
        
      } catch (error) {
        console.log('Worker 创建失败，回退到主线程解析');
        // 回退到主线程解析
        parseFileMainThread(file).then(resolve).catch(reject);
      }
    });
  };

  // 主线程解析（备选方案）
  const parseFileMainThread = (file) => {
    return new Promise((resolve, reject) => {
      if (file.name.endsWith('.csv')) {
        // 解析 CSV 文件
        Papa.parse(file, {
          header: true,
          skipEmptyLines: true,
          complete: (result) => {
            resolve({
              headers: result.meta.fields || [],
              data: result.data
            });
          },
          error: (error) => {
            reject(error);
          }
        });
      } else if (file.name.endsWith('.xlsx') || file.name.endsWith('.xls')) {
        // 解析 Excel 文件
        const reader = new FileReader();
        reader.onload = (e) => {
          try {
            const data = new Uint8Array(e.target.result);
            const workbook = XLSX.read(data, { type: 'array' });
            const sheetName = workbook.SheetNames[0];
            const worksheet = workbook.Sheets[sheetName];
            const jsonData = XLSX.utils.sheet_to_json(worksheet, { header: 1 });
            
            if (jsonData.length === 0) {
              reject(new Error('Excel 文件为空'));
              return;
            }
            
            const headers = jsonData[0];
            const dataRows = jsonData.slice(1).map(row => {
              const obj = {};
              headers.forEach((header, index) => {
                obj[header] = row[index] || '';
              });
              return obj;
            });
            
            resolve({
              headers: headers,
              data: dataRows
            });
          } catch (error) {
            reject(error);
          }
        };
        reader.onerror = () => reject(new Error('文件读取失败'));
        reader.readAsArrayBuffer(file);
      } else {
        reject(new Error('不支持的文件格式'));
      }
    });
  };

  // 处理文件选择按钮点击
  const handleFileSelect = (type) => {
    if (type === 'csv') {
      fileInput.current.accept = '.csv';
    } else if (type === 'excel') {
      fileInput.current.accept = '.xlsx,.xls';
    }
    fileInput.current.click();
  };

  // 選擇檔案就即刻解析前五行
  const handleFileChange = async (e) => {
    setError("");
    setSuccess("");
    setParsingStatus("");
    const file = e.target.files[0];
    if (!file) return;
    
    setSelectedFile(file);
    
    // 显示解析状态
    if (file.name.endsWith('.csv')) {
      setParsingStatus("正在后台解析 CSV 文件...");
    } else if (file.name.endsWith('.xlsx') || file.name.endsWith('.xls')) {
      setParsingStatus("正在后台解析 Excel 文件，请稍候...");
    }
    
    try {
      const result = await parseFile(file);
      setHeaders(result.headers);
      setPreview(result.data.slice(0, 5));
      setParsingStatus("文件解析完成！");
      
      // 2秒后清除状态
      setTimeout(() => {
        setParsingStatus("");
      }, 2000);
    } catch (error) {
      setError(`文件解析失败: ${error.message}`);
      setSelectedFile(null);
      setParsingStatus("");
    }
  };

  // 上传到后端
  const handleUpload = async () => {
    setError("");
    setSuccess("");
    setLoading(true);

    try {
      // Check if user has token
      const token = getToken();
      if (!token) {
        setError("Please login before uploading files");
        return;
      }

      // Check if file is selected
      if (!selectedFile) {
        setError("Please select a file to upload");
        return;
      }

      // Validate required fields (local validation)
      const missing = REQUIRED_FIELDS.filter(fieldGroup => {
        return !fieldGroup.alternatives.some(alt => headers.includes(alt));
      });
      if (missing.length > 0) {
        const missingNames = missing.map(f => f.name);
        setError(`Warning: Missing required fields: ${missingNames.join(", ")}`);
        return;
      }

      // Call backend API to upload
      const result = await uploadSensorData(selectedFile);
      
      setSuccess(`File uploaded successfully!
      - Filename: ${result.filename}
      - Rows: ${result.rows}
      - Columns: ${result.columns.length}
      - Column names: ${result.columns.join(", ")}
      - File ID: ${result.file_id}`);
      
      // 存储文件ID到全局状态
      if (result.file_id) {
        setFileId(result.file_id);
        console.log('File ID stored:', result.file_id);
      }
      
      // Clear local state
      setSelectedFile(null);
      setPreview([]);
      setHeaders([]);
      if (fileInput.current) {
        fileInput.current.value = "";
      }
      
    } catch (err) {
      console.error("Upload error:", err);
      setError(`Upload failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div 
      className="flex min-h-screen w-screen"
      style={{ backgroundColor: isDarkMode ? '#111827' : '#f0f0ff' }}
    >
      <Sidebar />
      <div className="flex-1 flex flex-col">
        {/* 標題列 */}
        <div 
          className="w-full text-center py-[20px] border-b border-[#888] dark:border-gray-600 shadow-sm"
          style={{ backgroundColor: isDarkMode ? '#1f2937' : '#aab4f8' }}
        >
          <span className="text-black dark:text-gray-100 font-bold tracking-widest italic text-[22px]" style={{ fontFamily: "'Comic Sans MS', cursive", letterSpacing: "0.12em" }}>
            CODE DANCE
          </span>
          {/* Connection status indicator */}
          <div className="absolute top-4 right-4 flex items-center">
            <div 
              className={`w-3 h-3 rounded-full mr-2 ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}
            ></div>
            <span className="text-sm text-black dark:text-gray-100">
              {isConnected ? 'Backend Connected' : 'Backend Disconnected'}
            </span>
          </div>
        </div>

        <div className="max-w-3xl mx-auto p-[32px] w-full">
          <h2 className="mb-[8px] text-lg font-semibold text-black dark:text-gray-100">Upload data</h2>
          
          {/* Authentication status notification */}
          {!getToken() && (
            <div className="mb-4 p-3 bg-yellow-100 dark:bg-yellow-900 border border-yellow-400 dark:border-yellow-600 rounded-lg">
              <p className="text-yellow-800 dark:text-yellow-200 text-sm">
                ⚠️ Please login before uploading files
              </p>
            </div>
          )}

          <div className="flex gap-[20px] mb-[16px]">
            <button 
              className="bg-[#aab4f8] dark:bg-gray-700 px-[32px] py-[4px] font-bold text-black dark:text-gray-100 hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition disabled:opacity-50" 
              onClick={() => handleFileSelect('csv')}
              disabled={loading || !isConnected}
              style={{ borderRadius: '12px' }}
            >
              CSV
            </button>
            <button 
              className="bg-[#aab4f8] dark:bg-gray-700 px-[32px] py-[4px] font-bold text-black dark:text-gray-100 hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition disabled:opacity-50" 
              onClick={() => handleFileSelect('excel')}
              disabled={loading || !isConnected}
              style={{ borderRadius: '12px' }}
            >
              Excel
            </button>
            <button 
              className="bg-[#aab4f8] dark:bg-gray-700 px-[32px] py-[4px] font-bold opacity-50 cursor-not-allowed text-black dark:text-gray-100"
              style={{ borderRadius: '12px' }}
              title="API integration coming soon"
            >
              Api
            </button>
          </div>
          
          {/* 隱藏的 file input */}
          <input
            type="file"
            ref={fileInput}
            style={{ display: "none" }}
            accept=".csv"
            onChange={handleFileChange}
          />
          
          <div className="mb-[12px] font-medium text-black dark:text-gray-100">Preview</div>
          
          {/* 解析状态提示 */}
          {parsingStatus && (
            <div className="text-blue-600 dark:text-blue-400 mb-[12px] p-3 bg-blue-50 dark:bg-blue-900 rounded-lg border border-blue-200 dark:border-blue-700 flex items-center">
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600 dark:border-blue-400 mr-2"></div>
              {parsingStatus}
            </div>
          )}
          <div 
            className="border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 mb-[12px] overflow-x-auto" 
            style={{ minHeight: 400, maxHeight: 600, borderRadius: '12px' }}
          >
            {preview.length > 0 ? (
              <table className="min-w-full text-sm">
                <thead className="bg-gray-50 dark:bg-gray-700">
                  <tr>
                    {headers.map((h) => <th key={h} className="border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-left font-semibold text-black dark:text-gray-100">{h}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {preview.map((row, i) => (
                    <tr key={i} className="hover:bg-gray-50 dark:hover:bg-gray-700">
                      {headers.map((h) => (
                        <td key={h} className="border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-black dark:text-gray-100">{row[h]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="text-gray-400 dark:text-gray-500 p-[32px] text-center text-lg">
                {loading ? "Uploading..." : "Please upload CSV file"}
              </div>
            )}
          </div>
          
          {/* 錯誤警告 */}
          {error && (
            <div className="text-red-500 dark:text-red-400 mb-[12px] p-3 bg-red-50 dark:bg-red-900 rounded-lg border border-red-200 dark:border-red-700">
              {error}
            </div>
          )}
          {success && (
            <div className="text-green-600 dark:text-green-400 mb-[12px] p-3 bg-green-50 dark:bg-green-900 rounded-lg border border-green-200 dark:border-green-700 whitespace-pre-line">
              {success}
            </div>
          )}
          
          <button
            className="bg-[#aab4f8] dark:bg-gray-700 px-[80px] py-[8px] font-bold mx-auto block text-black dark:text-gray-100 hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition disabled:opacity-50"
            onClick={handleUpload}
            disabled={!selectedFile || loading || !isConnected || !getToken() || parsingStatus}
            style={{ borderRadius: '12px' }}
          >
            {loading ? "Uploading..." : parsingStatus ? "Processing..." : "Upload"}
          </button>
          
          {/* Status information */}
          <div className="mt-4 text-center text-sm text-gray-500 dark:text-gray-400">
            {selectedFile && `Selected file: ${selectedFile.name}`}
          </div>
        </div>
      </div>
    </div>
  );
}

