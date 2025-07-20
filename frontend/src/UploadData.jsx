import React, { useRef, useState, useEffect } from "react";
import Papa from "papaparse";
import * as XLSX from 'xlsx';
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import { uploadSensorData, getToken } from "./api";
import DataPreviewTable from "./components/DataPreviewTable";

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
  const [selectedFile, setSelectedFile] = useState(null);
  const [parsingStatus, setParsingStatus] = useState("");
  const [uploadSuccess, setUploadSuccess] = useState(false); // 添加上传成功状态
  const [showLoadingAnimation, setShowLoadingAnimation] = useState(false); // 加载动画状态
  const { isDarkMode, setFileId } = useUser(); // 获取setFileId

  // 解析文件（支持 CSV 和 Excel）- 使用 Web Worker
  const parseFile = (file) => {
    return new Promise((resolve, reject) => {
      console.log('Start parsing file:', file.name, 'size:', file.size);
      
      // 尝试使用 Web Worker
      try {
        const worker = new Worker('/excel-worker.js');
        
        // 设置超时
        const timeout = setTimeout(() => {
          console.log('File parsing timeout');
          worker.terminate();
          reject(new Error('File parsing timeout, please check file format'));
        }, 120000); // 增加到2分钟超时
        
        worker.onmessage = (e) => {
          console.log('Worker returned message:', e.data);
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
          console.error('Worker error:', error);
          clearTimeout(timeout);
          worker.terminate();
          reject(new Error(`Worker error: ${error.message}`));
        };
        
        // 发送文件到 Worker
        const fileType = file.name.endsWith('.csv') ? 'csv' : 'excel';
        console.log('Sending file to Worker, type:', fileType);
        worker.postMessage({ file, type: fileType });
        
      } catch (error) {
        console.log('Worker creation failed, falling back to main thread parsing');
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
              reject(new Error('Excel file is empty'));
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
        reader.onerror = () => reject(new Error('File reading failed'));
        reader.readAsArrayBuffer(file);
      } else {
        reject(new Error('Unsupported file format'));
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
      setParsingStatus("Parsing CSV file in background...");
    } else if (file.name.endsWith('.xlsx') || file.name.endsWith('.xls')) {
      setParsingStatus("Parsing Excel file in background, please wait...");
    }
    
    try {
      // 显示加载动画
      setShowLoadingAnimation(true);
      
      const result = await parseFile(file);
      setHeaders(result.headers);
      setPreview(result.data.slice(0, 100));
      setParsingStatus("File parsing completed!");
      
      // 清除加载动画，稍后清除解析状态
      setTimeout(() => {
        setShowLoadingAnimation(false);
        setParsingStatus("");
      }, 1500);
    } catch (error) {
      setError(`File parsing failed: ${error.message}`);
      setSelectedFile(null);
      setParsingStatus("");
      setShowLoadingAnimation(false);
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
      
      // 触发上传成功动画
      setUploadSuccess(true);
      setTimeout(() => {
        setUploadSuccess(false);
      }, 3000);
      
      // Clear local state with delay for smooth transition
      setTimeout(() => {
        setSelectedFile(null);
        setPreview([]);
        setHeaders([]);
        if (fileInput.current) {
          fileInput.current.value = "";
        }
      }, 300);
      
    } catch (err) {
      console.error("Upload error:", err);
      setError(`Upload failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen w-screen relative app-background">
      {/* 科技感背景覆蓋層 */}
      <div className="absolute inset-0 tech-bg-blur"></div>
      
      <Sidebar />
      <div className="flex-1 flex flex-col relative z-10">
        {/* 科技感標題欄 */}
        <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg tech-glass-card">
          <span className="tech-title font-bold tracking-widest text-[22px] tech-float tracking-[0.12em]">
            CODE DANCE
          </span>
        </div>

        <div className="flex-1 flex items-center justify-center p-[32px]">
          <div className="max-w-[1300px] w-full tech-glass-card tech-border rounded-3xl p-12 shadow-tech-card">
            <h2 className="mb-[8px] text-lg font-semibold text-tech-cyan-400 tech-title" style={{marginLeft: '32px', marginRight: '32px'}}>Upload data</h2>
            
            {/* Authentication status notification */}
            {!getToken() && (
              <div className="mb-4 mx-8 p-3 bg-yellow-500/20 border border-yellow-400/30 rounded-lg tech-glass-card">
                <p className="text-yellow-300 text-sm">
                  ⚠️ Please login before uploading files
                </p>
              </div>
            )}

            <div className="flex gap-[20px] mb-[16px]" style={{marginLeft: '32px', marginRight: '32px'}}>
              <button 
                className="tech-button px-[32px] py-[8px] font-bold transition disabled:opacity-50 tech-pulse rounded-tech" 
                onClick={() => handleFileSelect('csv')}
                disabled={loading}
              >
                CSV
              </button>
              <button 
                className="tech-button px-[32px] py-[8px] font-bold transition disabled:opacity-50 tech-pulse rounded-tech" 
                onClick={() => handleFileSelect('excel')}
                disabled={loading}
              >
                Excel
              </button>
              <button 
                className="tech-button px-[32px] py-[8px] font-bold opacity-50 cursor-not-allowed rounded-tech"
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
            
            <div className="mb-[12px] font-medium text-tech-cyan-400" style={{marginLeft: '32px', marginRight: '32px'}}>Preview (Max 100 rows)</div>
            
            {/* 解析状态提示 */}
            {parsingStatus && (
                              <div className="text-tech-cyan-400 mb-[12px] mx-8 p-3 tech-glass-card rounded-lg border border-tech-cyan-400/30 flex items-center">
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-tech-cyan-400 mr-2"></div>
                {parsingStatus}
              </div>
            )}
            <div 
              className={`border border-tech-cyan-400/30 tech-glass-card mb-[12px] rounded-xl relative transition-all duration-700 ease-in-out ${showLoadingAnimation ? 'data-loading-animation' : ''} ${preview.length > 0 ? 'preview-expand' : ''}`}
              style={{
                marginLeft: '32px', 
                marginRight: '32px',
                height: preview.length > 0 ? 
                        (preview.length <= 16 ? '600px' : 
                        `min(${Math.min(800 + (preview.length - 16) * 10, 900)}px, calc(100vh - 350px))`) : '400px'
              }} 
            >
              {loading ? (
                <div className="flex items-center justify-center h-full min-h-[400px]">
                  <div className="text-white/60 text-lg">Uploading...</div>
                </div>
              ) : (
                <DataPreviewTable headers={headers} data={preview} />
              )}
            </div>
            
            {/* 錯誤警告 */}
            {error && (
                              <div className="text-red-400 mb-[12px] mx-8 p-3 bg-red-500/20 rounded-lg border border-red-400/30 tech-glass-card">
                {error}
              </div>
            )}
            {success && (
                              <div className="text-green-400 mb-[12px] mx-8 p-3 bg-green-500/20 rounded-lg border border-green-400/30 tech-glass-card whitespace-pre-line">
                {success}
              </div>
            )}
            
            <button
              className={`tech-button px-[80px] py-[12px] font-bold mx-auto block transition disabled:opacity-50 tech-glow mb-[20px] rounded-tech ${uploadSuccess ? 'upload-success-glow' : ''} ${selectedFile && !loading && !parsingStatus ? 'active-glow' : ''}`}
              onClick={handleUpload}
              disabled={!selectedFile || loading || !getToken() || parsingStatus}
              style={{ borderRadius: '12px' }}
            >
              {loading ? "Uploading..." : parsingStatus ? "Processing..." : "Upload"}
            </button>
            
            {/* Status information */}
            <div className="mt-4 text-center text-sm text-white/60">
              {selectedFile && `Selected file: ${selectedFile.name}`}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

