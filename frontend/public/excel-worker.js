// Excel 文件解析 Worker
importScripts('https://cdn.sheetjs.com/xlsx-0.19.3/package/dist/xlsx.full.min.js');

self.onmessage = function(e) {
  const { file, type } = e.data;
  
  try {
    if (type === 'excel') {
      // 解析 Excel 文件
      const reader = new FileReader();
      
      reader.onload = function(event) {
        try {
          const data = new Uint8Array(event.target.result);
          const workbook = XLSX.read(data, { 
            type: 'array',
            cellDates: true,
            cellNF: false,
            cellStyles: false
          });
          
          if (!workbook.SheetNames || workbook.SheetNames.length === 0) {
            self.postMessage({ error: 'Excel 文件没有工作表' });
            return;
          }
          
          const sheetName = workbook.SheetNames[0];
          const worksheet = workbook.Sheets[sheetName];
          
          if (!worksheet) {
            self.postMessage({ error: '无法读取工作表' });
            return;
          }
          
          const jsonData = XLSX.utils.sheet_to_json(worksheet, { 
            header: 1,
            defval: ''
          });
          
          if (jsonData.length === 0) {
            self.postMessage({ error: 'Excel 文件为空' });
            return;
          }
          
          const headers = jsonData[0].map(header => header || `Column${jsonData[0].indexOf(header) + 1}`);
          const dataRows = jsonData.slice(1).map(row => {
            const obj = {};
            headers.forEach((header, index) => {
              obj[header] = row[index] !== undefined ? row[index] : '';
            });
            return obj;
          });
          
          self.postMessage({ 
            success: true,
            headers: headers,
            data: dataRows
          });
          
        } catch (error) {
          self.postMessage({ error: `Excel 文件解析失败: ${error.message}` });
        }
      };
      
      reader.onerror = function() {
        self.postMessage({ error: '文件读取失败' });
      };
      
      reader.readAsArrayBuffer(file);
      
    } else if (type === 'csv') {
      // 解析 CSV 文件
      const reader = new FileReader();
      
      reader.onload = function(event) {
        try {
          const text = event.target.result;
          const lines = text.split('\n');
          const headers = lines[0].split(',').map(h => h.trim().replace(/"/g, ''));
          const dataRows = lines.slice(1).filter(line => line.trim()).map(line => {
            const values = line.split(',').map(v => v.trim().replace(/"/g, ''));
            const obj = {};
            headers.forEach((header, index) => {
              obj[header] = values[index] || '';
            });
            return obj;
          });
          
          self.postMessage({ 
            success: true,
            headers: headers,
            data: dataRows
          });
          
        } catch (error) {
          self.postMessage({ error: `CSV 文件解析失败: ${error.message}` });
        }
      };
      
      reader.onerror = function() {
        self.postMessage({ error: '文件读取失败' });
      };
      
      reader.readAsText(file);
    }
    
  } catch (error) {
    self.postMessage({ error: `文件处理失败: ${error.message}` });
  }
}; 