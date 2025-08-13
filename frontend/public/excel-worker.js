// excel file parsing worker
importScripts(
  "https://cdn.sheetjs.com/xlsx-0.19.3/package/dist/xlsx.full.min.js"
);

self.onmessage = function (e) {
  const { file, type, sheetIndex } = e.data;

  try {
    if (type === "excel") {
      // parse excel file
      const reader = new FileReader();

      reader.onload = function (event) {
        try {
          const data = new Uint8Array(event.target.result);
          const workbook = XLSX.read(data, {
            type: "array",
            cellDates: true,
            cellNF: false,
            cellStyles: false,
          });

          if (!workbook.SheetNames || workbook.SheetNames.length === 0) {
            self.postMessage({ error: "Excel file has no worksheets" });
            return;
          }

          // if only get worksheet list
          if (sheetIndex === -1) {
            self.postMessage({
              success: true,
              sheetNames: workbook.SheetNames,
              totalSheets: workbook.SheetNames.length,
            });
            return;
          }

          // use specified worksheet index, if not specified, use the first one
          const selectedIndex =
            sheetIndex !== undefined && sheetIndex >= 0 ? sheetIndex : 0;
          const sheetName = workbook.SheetNames[selectedIndex];
          const worksheet = workbook.Sheets[sheetName];

          if (!worksheet) {
            self.postMessage({ error: "Unable to read worksheet" });
            return;
          }

          const jsonData = XLSX.utils.sheet_to_json(worksheet, {
            header: 1,
            defval: "",
          });

          if (jsonData.length === 0) {
            self.postMessage({ error: "Excel file is empty" });
            return;
          }

          // check if the first row is empty (no header)
          const hasValidHeader = jsonData[0].some(
            (header) => header && header.toString().trim() !== ""
          );
          if (!hasValidHeader) {
            self.postMessage({ error: "Excel file has no header row" });
            return;
          }

          // first mark all columns, check which columns are completely empty
          const columnHasData = new Array(jsonData[0].length).fill(false);

          // check header row
          jsonData[0].forEach((header, index) => {
            if (header && header.toString().trim() !== "") {
              columnHasData[index] = true;
            }
          });

          // check data row
          jsonData.slice(1).forEach((row) => {
            row.forEach((cell, index) => {
              if (cell && cell.toString().trim() !== "") {
                columnHasData[index] = true;
              }
            });
          });

          // only keep columns with data
          const validColumns = [];
          const validHeaders = [];
          jsonData[0].forEach((header, index) => {
            if (columnHasData[index]) {
              validColumns.push(index);
              validHeaders.push(header || `Column${validColumns.length}`);
            }
          });

          // build data based on valid columns
          const dataRows = jsonData.slice(1).map((row) => {
            const obj = {};
            validColumns.forEach((colIndex, i) => {
              obj[validHeaders[i]] =
                row[colIndex] !== undefined ? row[colIndex] : "";
            });
            return obj;
          });

          // check if there are data rows
          if (dataRows.length === 0) {
            self.postMessage({ error: "Excel file has no data rows" });
            return;
          }

          self.postMessage({
            success: true,
            headers: validHeaders,
            data: dataRows,
            sheetName: sheetName,
            sheetIndex: selectedIndex,
            totalSheets: workbook.SheetNames.length,
            sheetNames: workbook.SheetNames,
          });
        } catch (error) {
          self.postMessage({
            error: `Excel file parsing failed: ${error.message}`,
          });
        }
      };

      reader.onerror = function () {
        self.postMessage({ error: "File reading failed" });
      };

      reader.readAsArrayBuffer(file);
    } else if (type === "csv") {
      // parse CSV file
      const reader = new FileReader();

      reader.onload = function (event) {
        try {
          const text = event.target.result;
          const lines = text.split("\n").filter((line) => line.trim()); // filter out empty lines

          // check if the CSV file is empty
          if (lines.length === 0) {
            self.postMessage({ error: "CSV file is empty" });
            return;
          }

          const allHeaders = lines[0]
            .split(",")
            .map((h) => h.trim().replace(/"/g, ""));

          // check if the first row is empty (no header)
          const hasValidHeader = allHeaders.some(
            (header) => header && header.trim() !== ""
          );
          if (!hasValidHeader) {
            self.postMessage({ error: "CSV file has no header row" });
            return;
          }

          // check which columns have data
          const columnHasData = new Array(allHeaders.length).fill(false);

          // check header row
          allHeaders.forEach((header, index) => {
            if (header && header.trim() !== "") {
              columnHasData[index] = true;
            }
          });

          // check data row
          lines
            .slice(1)
            .filter((line) => line.trim())
            .forEach((line) => {
              const values = line
                .split(",")
                .map((v) => v.trim().replace(/"/g, ""));
              values.forEach((value, index) => {
                if (value && value.trim() !== "") {
                  columnHasData[index] = true;
                }
              });
            });

          // only keep columns with data
          const validColumns = [];
          const validHeaders = [];
          allHeaders.forEach((header, index) => {
            if (columnHasData[index]) {
              validColumns.push(index);
              validHeaders.push(header || `Column${validColumns.length}`);
            }
          });

          // build data based on valid columns
          const dataRows = lines
            .slice(1)
            .filter((line) => line.trim())
            .map((line) => {
              const values = line
                .split(",")
                .map((v) => v.trim().replace(/"/g, ""));
              const obj = {};
              validColumns.forEach((colIndex, i) => {
                obj[validHeaders[i]] = values[colIndex] || "";
              });
              return obj;
            });

          // check if there are data rows
          if (dataRows.length === 0) {
            self.postMessage({ error: "CSV file has no data rows" });
            return;
          }

          self.postMessage({
            success: true,
            headers: validHeaders,
            data: dataRows,
          });
        } catch (error) {
          self.postMessage({
            error: `CSV file parsing failed: ${error.message}`,
          });
        }
      };

      reader.onerror = function () {
        self.postMessage({ error: "File reading failed" });
      };

      reader.readAsText(file);
    }
  } catch (error) {
    self.postMessage({ error: `File processing failed: ${error.message}` });
  }
};
