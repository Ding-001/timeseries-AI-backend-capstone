import React, { useRef, useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Papa from "papaparse";
import * as XLSX from 'xlsx';
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import { uploadSensorData, getToken } from "./api";
import DataPreviewTable from "./components/DataPreviewTable";
import Copyright from "./Copyright";

// Required fields for building sensor data (supporting both naming conventions)
const REQUIRED_FIELDS = [
  { alternatives: ["BuildingId", "BuildingIdentifier"], name: "Building ID" },
  { alternatives: ["SpaceId", "SpaceIdentifier"], name: "Space ID" },
  { alternatives: ["Level"], name: "Level" },
  { alternatives: ["Timeslot"], name: "Timeslot" }
];

export default function UploadData() {
  const navigate = useNavigate();
  const fileInput = useRef(null);
  const workerRef = useRef(null); // 保存worker引用
  const currentFileRef = useRef(null); // 保存当前处理的文件引用
  const sheetButtonsContainerRef = useRef(null); // Excel sheet按钮容器引用
  const [preview, setPreview] = useState([]);
  const [headers, setHeaders] = useState([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [parsingStatus, setParsingStatus] = useState("");
  const [uploadSuccess, setUploadSuccess] = useState(false); // 添加上传成功状态
  const [showLoadingAnimation, setShowLoadingAnimation] = useState(false); // 加载动画状态
  const [sheetNames, setSheetNames] = useState([]); // 工作表名称列表
  const [selectedSheetIndex, setSelectedSheetIndex] = useState(0); // 当前选中的工作表
  const [isExcelFile, setIsExcelFile] = useState(false); // 是否是Excel文件
  const [isSheetSelectorExpanded, setIsSheetSelectorExpanded] = useState(true); // 控制sheet选择器的展开/折叠，默认展开
  const [isMultiLine, setIsMultiLine] = useState(false); // 按钮是否换行
  const [hasInitialized, setHasInitialized] = useState(false); // 是否已初始化
  const { isDarkMode, setFileId, sidebarOpen } = useUser(); // 获取setFileId和sidebar状态

  // 清理之前的worker
  const cleanupWorker = () => {
    if (workerRef.current) {
      workerRef.current.terminate();
      workerRef.current = null;
      console.log('Previous worker terminated');
    }
  };

  // 组件卸载时清理
  useEffect(() => {
    return () => {
      cleanupWorker();
    };
  }, []);

  // 检测Excel sheet按钮是否换行，自动调整展开状态
  useEffect(() => {
    const checkButtonLayout = () => {
      if (!sheetButtonsContainerRef.current || !isExcelFile || sheetNames.length <= 1) {
        return;
      }

      // 获取所有按钮
      const buttons = sheetButtonsContainerRef.current.querySelectorAll('button');
      if (buttons.length === 0) return;

      // 检查按钮是否在同一行
      let isMultiLine = false;
      let firstButtonTop = null;

      buttons.forEach(button => {
        const rect = button.getBoundingClientRect();
        if (firstButtonTop === null) {
          firstButtonTop = rect.top;
        } else if (Math.abs(rect.top - firstButtonTop) > 5) {
          // 如果按钮的top位置相差超过5px，说明换行了
          isMultiLine = true;
        }
      });

      // 更新换行状态
      setIsMultiLine(isMultiLine);
      
      // 根据是否换行来自动调整展开状态
      if (isMultiLine) {
        // 如果按钮换行了，保持当前状态（用户可以手动控制）
        if (!hasInitialized) {
          setIsSheetSelectorExpanded(false);
          setHasInitialized(true);
        }
      } else {
        // 如果按钮在一行，自动展开显示所有按钮
        setIsSheetSelectorExpanded(true);
      }
    };

    // 使用 ResizeObserver 监听容器大小变化
    let resizeObserver;
    if (sheetButtonsContainerRef.current && isExcelFile && sheetNames.length > 1) {
      resizeObserver = new ResizeObserver(() => {
        requestAnimationFrame(checkButtonLayout);
      });
      resizeObserver.observe(sheetButtonsContainerRef.current);
    }

    // 监听窗口大小变化
    const handleResize = () => {
      requestAnimationFrame(checkButtonLayout);
    };
    window.addEventListener('resize', handleResize);

    // 初始检测和延迟检测
    checkButtonLayout();
    const timeoutId1 = setTimeout(checkButtonLayout, 100);
    const timeoutId2 = setTimeout(checkButtonLayout, 350); // 等待动画完成后再检测一次

    return () => {
      if (resizeObserver) {
        resizeObserver.disconnect();
      }
      window.removeEventListener('resize', handleResize);
      clearTimeout(timeoutId1);
      clearTimeout(timeoutId2);
    };
  }, [isExcelFile, sheetNames, isSheetSelectorExpanded]);

  // 获取Excel文件的工作表列表
  const getExcelSheets = (file) => {
    return new Promise((resolve, reject) => {
      const worker = new Worker('/excel-worker.js');
      
      worker.onmessage = (e) => {
        worker.terminate();
        if (e.data.error) {
          reject(new Error(e.data.error));
        } else {
          resolve(e.data.sheetNames);
        }
      };
      
      worker.onerror = (error) => {
        worker.terminate();
        reject(error);
      };
      
      worker.postMessage({ file, type: 'excel', sheetIndex: -1 });
    });
  };

  // 解析文件（支持 CSV 和 Excel）- 使用 Web Worker
  const parseFile = (file, sheetIndex = 0) => {
    return new Promise((resolve, reject) => {
      console.log('Start parsing file:', file.name, 'size:', file.size);
      
      // 清理之前的worker
      cleanupWorker();
      
      // 尝试使用 Web Worker
      try {
        const worker = new Worker('/excel-worker.js');
        workerRef.current = worker; // 保存worker引用
        
        // 设置超时
        const timeout = setTimeout(() => {
          console.log('File parsing timeout');
          if (workerRef.current === worker) {
            worker.terminate();
            workerRef.current = null;
          }
          reject(new Error('File parsing timeout, please check file format'));
        }, 120000); // 增加到2分钟超时
        
        worker.onmessage = (e) => {
          console.log('Worker returned message:', e.data);
          clearTimeout(timeout);
          if (workerRef.current === worker) {
            worker.terminate();
            workerRef.current = null;
          }
          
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
          if (workerRef.current === worker) {
            worker.terminate();
            workerRef.current = null;
          }
          reject(new Error(`Worker error: ${error.message}`));
        };
        
        // 发送文件到 Worker
        const fileType = file.name.endsWith('.csv') ? 'csv' : 'excel';
        console.log('Sending file to Worker, type:', fileType, 'sheetIndex:', sheetIndex);
        worker.postMessage({ file, type: fileType, sheetIndex });
        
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
    // 清理之前的worker，防止旧文件处理覆盖新文件
    cleanupWorker();
    
    setError("");
    setSuccess("");
    setParsingStatus("");
    setPreview([]); // 清空预览数据
    setHeaders([]); // 清空表头
    const file = e.target.files[0];
    if (!file) {
      // 用户取消了文件选择
      setSelectedFile(null);
      currentFileRef.current = null;
      setSheetNames([]);
      setSelectedSheetIndex(0);
      setIsExcelFile(false);
      return;
    }
    
    setSelectedFile(file);
    currentFileRef.current = file; // 保存当前文件引用
    
    // 检查是否是Excel文件
    const isExcel = file.name.endsWith('.xlsx') || file.name.endsWith('.xls');
    setIsExcelFile(isExcel);
    
    // 显示解析状态
    if (file.name.endsWith('.csv')) {
      setParsingStatus("Parsing CSV file in background...");
    } else if (isExcel) {
      setParsingStatus("Loading Excel sheets...");
    }
    
    try {
      // 显示加载动画
      setShowLoadingAnimation(true);
      
      if (isExcel) {
        // 获取Excel工作表列表
        const sheets = await getExcelSheets(file);
        
        // 验证是否仍是当前文件
        if (currentFileRef.current !== file) {
          console.log('File changed, ignoring results');
          return;
        }
        
        setSheetNames(sheets);
        setSelectedSheetIndex(0); // 默认选择第一个工作表
        
        // 默认解析第一个工作表
        const result = await parseFile(file, 0);
        
        // 再次验证是否仍是当前文件
        if (currentFileRef.current !== file) {
          console.log('File changed, ignoring parse results');
          return;
        }
        
        setHeaders(result.headers);
        setPreview(result.data.slice(0, 100));
        setParsingStatus("File parsing completed!");
      } else {
        // CSV文件直接解析
        const result = await parseFile(file);
        
        // 验证是否仍是当前文件
        if (currentFileRef.current !== file) {
          console.log('File changed, ignoring parse results');
          return;
        }
        
        setHeaders(result.headers);
        setPreview(result.data.slice(0, 100));
        setParsingStatus("File parsing completed!");
      }
      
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
      setSheetNames([]);
      setIsExcelFile(false);
    }
  };

  // 处理工作表选择
  const handleSheetSelect = async (sheetIndex) => {
    setError("");
    setParsingStatus("Parsing selected sheet...");
    setSelectedSheetIndex(sheetIndex);
    
    const currentFile = selectedFile;
    
    try {
      setShowLoadingAnimation(true);
      
      const result = await parseFile(selectedFile, sheetIndex);
      
      // 验证文件是否已更改
      if (currentFileRef.current !== currentFile) {
        console.log('File changed during sheet selection, ignoring results');
        return;
      }
      
      setHeaders(result.headers);
      setPreview(result.data.slice(0, 100));
      setParsingStatus("Sheet parsing completed!");
      
      setTimeout(() => {
        setShowLoadingAnimation(false);
        setParsingStatus("");
      }, 1500);
    } catch (error) {
      setError(`Sheet parsing failed: ${error.message}`);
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
      
      // 根据is_new_upload字段区分英文提示
      if (result.is_new_upload === false) {
        setSuccess(`This file has already been uploaded. Using cached data.\n- Filename: ${result.filename}\n- File ID: ${result.file_id}`);
      } else {
        setSuccess(`File uploaded successfully!\n- Filename: ${result.filename}\n- Rows: ${result.rows}\n- Columns: ${result.columns.length}\n- Column names: ${result.columns.join(", ")}\n- File ID: ${result.file_id}`);
      }
      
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
        setSheetNames([]);
        setSelectedSheetIndex(0);
        setIsExcelFile(false);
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

        {/* 内容区域 - 禁用滚动 */}
        <div className="flex-1 overflow-hidden">
          <div className="flex items-center justify-center p-[12px] h-full">
          <div className={`w-full tech-glass-card tech-border rounded-3xl p-6 shadow-tech-card ${headers.length > 8 ? '' : 'max-w-[1300px]'}`} 
               style={{
                 maxHeight: 'calc(100vh - 100px)',
                 maxWidth: headers.length > 8 ? `min(${800 + headers.length * 150}px, calc(100vw - ${sidebarOpen ? '240px' : '96px'}))` : '',
                 margin: '0 auto',
                 transition: 'max-width 0.7s ease-in-out',
                 overflow: 'hidden'
               }}>
            <h2 className="mb-[6px] text-lg font-semibold text-tech-cyan-400 tech-title" style={{marginLeft: '32px', marginRight: '32px'}}>Upload data</h2>
            
            {/* Authentication status notification */}
            {!getToken() && (
              <div className="mb-4 mx-8 p-3 bg-yellow-500/20 border border-yellow-400/30 rounded-lg tech-glass-card">
                <p className="text-yellow-300 text-sm">
                  Please login before uploading files
                </p>
              </div>
            )}

            <div className="flex gap-[20px] mb-[8px]" style={{marginLeft: '32px', marginRight: '32px'}}>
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
            </div>
            
            {/* 隱藏的 file input */}
            <input
              type="file"
              ref={fileInput}
              style={{ display: "none" }}
              accept=".csv"
              onChange={handleFileChange}
            />
            
            {/* Excel工作表选择器 */}
            {isExcelFile && sheetNames.length > 1 && (
              <div className="mb-[12px]" style={{marginLeft: '32px', marginRight: '32px'}}>
                <div className="mb-[8px] font-medium text-tech-cyan-400 animate-fade-in flex items-center justify-between">
                  <span>Select Excel Sheet:</span>
                  {/* 只在按钮换行时显示展开/折叠按钮 */}
                  {isMultiLine && (
                    <button
                      className="px-[12px] py-[4px] text-xs font-medium text-tech-cyan-400/60 border border-tech-cyan-400/30 rounded-tech hover:text-tech-cyan-400 hover:border-tech-cyan-400/60 transition-all duration-200"
                      onClick={() => setIsSheetSelectorExpanded(!isSheetSelectorExpanded)}
                    >
                      {isSheetSelectorExpanded ? 'Collapse' : 'Expand'} ({sheetNames[selectedSheetIndex]})
                    </button>
                  )}
                </div>
                {/* 使用grid和高度控制来避免折叠时的空白空间 */}
                <div 
                  className={`grid transition-all duration-300 ease-in-out`}
                  style={{
                    gridTemplateRows: isSheetSelectorExpanded ? '1fr' : '0fr',
                  }}
                >
                  <div className="overflow-hidden">
                    <div ref={sheetButtonsContainerRef} className="flex gap-[12px] flex-wrap pb-[8px] pt-[8px] px-[8px]">
                      {sheetNames.map((sheetName, index) => (
                        <button
                          key={index}
                          className={`px-[20px] py-[8px] text-sm font-medium transition-all duration-200 rounded-tech border-2 ${
                            selectedSheetIndex === index 
                              ? 'bg-tech-cyan-400 text-slate-900 border-tech-cyan-400 shadow-tech-cyan' 
                              : 'bg-transparent text-tech-cyan-400/60 border-tech-cyan-400/30 hover:text-tech-cyan-400 hover:border-tech-cyan-400/60 hover:bg-tech-cyan-400/10'
                          }`}
                          onClick={() => {
                            handleSheetSelect(index);
                          }}
                          disabled={loading || showLoadingAnimation}
                          style={{
                            boxShadow: selectedSheetIndex === index 
                              ? '0 0 10px rgba(6, 182, 212, 0.6), inset 0 0 15px rgba(6, 182, 212, 0.2)' 
                              : 'none'
                          }}
                        >
                          {sheetName}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}
            
            <div className={`font-medium text-tech-cyan-400 flex items-center justify-between ${isExcelFile && sheetNames.length > 1 ? 'mt-[12px] mb-[8px]' : 'mt-[4px] mb-[8px]'}`} style={{marginLeft: '32px', marginRight: '32px'}}>
              <span>Preview (Max 100 rows)</span>
              {selectedFile && <span className="text-sm text-tech-cyan-400/60 font-normal">Selected: {selectedFile.name}</span>}
            </div>
            
            {/* 解析状态提示 */}
            <div className={`text-tech-cyan-400 flex items-center justify-center overflow-hidden transition-all duration-700 ease-in-out ${
              parsingStatus ? 'opacity-100 max-h-[40px] mb-[12px]' : 'opacity-0 max-h-0 mb-0'
            }`} style={{marginLeft: '32px', marginRight: '32px'}}>
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-tech-cyan-400 mr-3"></div>
              <span className="animate-pulse">{parsingStatus || ''}</span>
            </div>
            
            {/* 错误提示 */}
            <div className={`text-red-400 flex items-center justify-center overflow-hidden transition-all duration-700 ease-in-out ${
              error && !parsingStatus ? 'opacity-100 max-h-[40px] mb-[12px]' : 'opacity-0 max-h-0 mb-0'
            }`} style={{marginLeft: '32px', marginRight: '32px'}}>
              <span>{error || ''}</span>
            </div>
            <div 
              className={`border border-tech-cyan-400/30 tech-glass-card mb-[12px] rounded-xl relative ${showLoadingAnimation ? 'data-loading-animation' : ''} ${preview.length > 0 ? 'preview-expand' : ''}`}
              style={{
                marginLeft: headers.length > 10 ? '16px' : '32px', 
                marginRight: headers.length > 10 ? '16px' : '32px',
                transition: 'height 0.7s ease-in-out, margin 0.7s ease-in-out',
                height: preview.length > 0 ? 
                        (preview.length < 16 
                          ? '300px' 
                          : `min(${100 + preview.length * 30}px, calc(100vh - ${isExcelFile && sheetNames.length > 1 ? '500px' : '450px'}))`)
                        : '300px'
              }} 
            >
              {loading ? (
                <div className="flex items-center justify-center h-full min-h-[300px]">
                  <div className="text-white/60 text-lg">Uploading...</div>
                </div>
              ) : (
                <DataPreviewTable headers={headers} data={preview} hasFileSelected={!!selectedFile} success={success} />
              )}
            </div>
            
            
            {!success ? (
              // 只有Upload按钮时，居中显示
              <button
                className={`tech-button px-[80px] py-[10px] font-bold transition-all duration-500 disabled:opacity-50 tech-glow mb-[16px] rounded-tech mx-auto block ${uploadSuccess ? 'upload-success-glow' : ''} ${selectedFile && !loading && !parsingStatus ? 'active-glow' : ''}`}
                onClick={handleUpload}
                disabled={!selectedFile || loading || !getToken() || parsingStatus}
                style={{ borderRadius: '12px' }}
              >
                {loading ? "Uploading..." : parsingStatus ? "Processing..." : "Upload"}
              </button>
            ) : (
              // 上传成功后，显示两个按钮
              <div className="flex items-center justify-center gap-[20px] mb-[16px] animate-fade-in">
                <button
                  className={`tech-button px-[80px] py-[10px] font-bold transition disabled:opacity-50 tech-glow rounded-tech ${uploadSuccess ? 'upload-success-glow' : ''}`}
                  onClick={handleUpload}
                  disabled={!selectedFile || loading || !getToken() || parsingStatus}
                  style={{ borderRadius: '12px' }}
                >
                  Upload
                </button>
                
                <button
                  className="tech-button px-[60px] py-[10px] font-bold tech-glow rounded-tech active-glow"
                  onClick={() => navigate('/ask')}
                  style={{ borderRadius: '12px' }}
                >
                  Ask Question
                </button>
              </div>
            )}
          </div>
        </div>
        </div>
      </div>
      <Copyright />
    </div>
  );
}

