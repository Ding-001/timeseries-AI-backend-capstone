// Excel 文件解析 Worker
importScripts('https://cdn.sheetjs.com/xlsx-0.19.3/package/dist/xlsx.full.min.js');

self.onmessage = function(e) {
  const { file, type, sheetIndex } = e.data;
  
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
            self.postMessage({ error: 'Excel file has no worksheets' });
            return;
          }
          
          // 如果只是获取工作表列表
          if (sheetIndex === -1) {
            self.postMessage({ 
              success: true,
              sheetNames: workbook.SheetNames,
              totalSheets: workbook.SheetNames.length
            });
            return;
          }
          
          // 使用指定的工作表索引，如果没有指定则使用第一个
          const selectedIndex = sheetIndex !== undefined && sheetIndex >= 0 ? sheetIndex : 0;
          const sheetName = workbook.SheetNames[selectedIndex];
          const worksheet = workbook.Sheets[sheetName];
          
          if (!worksheet) {
            self.postMessage({ error: 'Unable to read worksheet' });
            return;
          }
          
          const jsonData = XLSX.utils.sheet_to_json(worksheet, { 
            header: 1,
            defval: ''
          });
          
          if (jsonData.length === 0) {
            self.postMessage({ error: 'Excel file is empty' });
            return;
          }
          
          // 检查第一行是否都是空的（没有标题）
          const hasValidHeader = jsonData[0].some(header => header && header.toString().trim() !== '');
          if (!hasValidHeader) {
            self.postMessage({ error: 'Excel file has no header row' });
            return;
          }
          
          // 首先标记所有列，检查哪些列完全为空
          const columnHasData = new Array(jsonData[0].length).fill(false);
          
          // 检查标题行
          jsonData[0].forEach((header, index) => {
            if (header && header.toString().trim() !== '') {
              columnHasData[index] = true;
            }
          });
          
          // 检查数据行
          jsonData.slice(1).forEach(row => {
            row.forEach((cell, index) => {
              if (cell && cell.toString().trim() !== '') {
                columnHasData[index] = true;
              }
            });
          });
          
          // 只保留有数据的列
          const validColumns = [];
          const validHeaders = [];
          jsonData[0].forEach((header, index) => {
            if (columnHasData[index]) {
              validColumns.push(index);
              validHeaders.push(header || `Column${validColumns.length}`);
            }
          });
          
          // 根据有效列构建数据
          const dataRows = jsonData.slice(1).map(row => {
            const obj = {};
            validColumns.forEach((colIndex, i) => {
              obj[validHeaders[i]] = row[colIndex] !== undefined ? row[colIndex] : '';
            });
            return obj;
          });
          
          // 检查是否有数据行
          if (dataRows.length === 0) {
            self.postMessage({ error: 'Excel file has no data rows' });
            return;
          }
          
          self.postMessage({ 
            success: true,
            headers: validHeaders,
            data: dataRows,
            sheetName: sheetName,
            sheetIndex: selectedIndex,
            totalSheets: workbook.SheetNames.length,
            sheetNames: workbook.SheetNames
          });
          
        } catch (error) {
          self.postMessage({ error: `Excel file parsing failed: ${error.message}` });
        }
      };
      
      reader.onerror = function() {
        self.postMessage({ error: 'File reading failed' });
      };
      
      reader.readAsArrayBuffer(file);
      
    } else if (type === 'csv') {
      // 解析 CSV 文件
      const reader = new FileReader();
      
      reader.onload = function(event) {
        try {
          const text = event.target.result;
          const lines = text.split('\n').filter(line => line.trim()); // 过滤掉空行
          
          // 检查CSV文件是否为空
          if (lines.length === 0) {
            self.postMessage({ error: 'CSV file is empty' });
            return;
          }
          
          const allHeaders = lines[0].split(',').map(h => h.trim().replace(/"/g, ''));
          
          // 检查第一行是否都是空的（没有标题）
          const hasValidHeader = allHeaders.some(header => header && header.trim() !== '');
          if (!hasValidHeader) {
            self.postMessage({ error: 'CSV file has no header row' });
            return;
          }
          
          // 检查哪些列有数据
          const columnHasData = new Array(allHeaders.length).fill(false);
          
          // 检查标题行
          allHeaders.forEach((header, index) => {
            if (header && header.trim() !== '') {
              columnHasData[index] = true;
            }
          });
          
          // 检查数据行
          lines.slice(1).filter(line => line.trim()).forEach(line => {
            const values = line.split(',').map(v => v.trim().replace(/"/g, ''));
            values.forEach((value, index) => {
              if (value && value.trim() !== '') {
                columnHasData[index] = true;
              }
            });
          });
          
          // 只保留有数据的列
          const validColumns = [];
          const validHeaders = [];
          allHeaders.forEach((header, index) => {
            if (columnHasData[index]) {
              validColumns.push(index);
              validHeaders.push(header || `Column${validColumns.length}`);
            }
          });
          
          // 根据有效列构建数据
          const dataRows = lines.slice(1).filter(line => line.trim()).map(line => {
            const values = line.split(',').map(v => v.trim().replace(/"/g, ''));
            const obj = {};
            validColumns.forEach((colIndex, i) => {
              obj[validHeaders[i]] = values[colIndex] || '';
            });
            return obj;
          });
          
          // 检查是否有数据行
          if (dataRows.length === 0) {
            self.postMessage({ error: 'CSV file has no data rows' });
            return;
          }
          
          self.postMessage({ 
            success: true,
            headers: validHeaders,
            data: dataRows
          });
          
        } catch (error) {
          self.postMessage({ error: `CSV file parsing failed: ${error.message}` });
        }
      };
      
      reader.onerror = function() {
        self.postMessage({ error: 'File reading failed' });
      };
      
      reader.readAsText(file);
    }
    
  } catch (error) {
    self.postMessage({ error: `File processing failed: ${error.message}` });
  }
}; 