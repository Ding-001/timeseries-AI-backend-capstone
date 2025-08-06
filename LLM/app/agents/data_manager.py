"""
Data Manager Agent - 数据管理智能体
负责文件上传、数据预处理、向量化存储和文件管理
"""

import os
import uuid
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Any
import hashlib
import json
from datetime import datetime

from .base_agent import BaseAgent, AgentRequest, AgentResponse
from app.services.model_manager import ModelManager


class DataManagerAgent(BaseAgent):
    """
    数据管理智能体
    
    核心职责：
    1. 接收用户上传的CSV文件
    2. 数据预处理和格式标准化
    3. 文件索引和版本管理
    4. 数据安全和隐私保护
    """
    
    def __init__(self, model_manager: ModelManager, storage_path: str = "storage"):
        super().__init__("DataManager", model_manager)
        self.storage_path = Path(storage_path)
        self.uploads_path = self.storage_path / "uploads"
        self.cache_path = self.storage_path / "cache"
        self.file_registry = {}  # 文件注册表
        
    async def _initialize_agent(self):
        """初始化数据管理智能体"""
        # 确保存储目录存在
        self.uploads_path.mkdir(parents=True, exist_ok=True)
        self.cache_path.mkdir(parents=True, exist_ok=True)
        
        # 加载文件注册表
        await self._load_file_registry()
        
        self.logger.info("Data Manager Agent initialized")
    
    async def _original_initialize_agent(self):
        """初始化数据管理智能体"""
        # 确保存储目录存在
        self.uploads_path.mkdir(parents=True, exist_ok=True)
        self.cache_path.mkdir(parents=True, exist_ok=True)
        
        # 加载文件注册表
        await self._load_file_registry()
        
        # 设置能力列表
        self.capabilities = [
            "csv_file_upload",
            "data_preprocessing", 
            "file_management",
            "data_summarization",
            "format_validation"
        ]
        
        self.logger.info("Data Manager Agent initialized with storage capabilities")
    
    async def process_request(self, request: AgentRequest) -> AgentResponse:
        """处理数据管理请求"""
        try:
            start_time = self.logger.info(f"Processing {request.request_type} request")
            
            if request.request_type == "upload_csv":
                result, exec_time = await self._measure_execution_time(
                    self._handle_csv_upload, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "get_file_info":
                result, exec_time = await self._measure_execution_time(
                    self._get_file_info, request.data.get("file_id")
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "list_user_files":
                result, exec_time = await self._measure_execution_time(
                    self._list_user_files, request.user_id
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "delete_file":
                result, exec_time = await self._measure_execution_time(
                    self._delete_file, request.data.get("file_id"), request.user_id
                )
                return self._create_success_response(result, exec_time)
                
            else:
                return self._create_error_response(f"Unsupported request type: {request.request_type}")
                
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return self._create_error_response(str(e))
    
    async def _handle_csv_upload(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理CSV文件上传"""
        file_content = data.get("file_content")
        filename = data.get("filename", "unknown.csv")
        user_id = data.get("user_id")
        
        if not file_content:
            raise ValueError("No file content provided")
        
        # 生成文件ID
        file_id = str(uuid.uuid4())
        
        # 解析CSV数据
        try:
            # 假设file_content是CSV字符串
            if isinstance(file_content, str):
                import io
                df = pd.read_csv(io.StringIO(file_content))
            else:
                # 如果是字节数据
                df = pd.read_csv(io.BytesIO(file_content))
                
        except Exception as e:
            raise ValueError(f"Failed to parse CSV file: {e}")
        
        # 数据预处理
        processed_data = await self._preprocess_data(df)
        
        # 生成数据摘要
        data_summary = await self._generate_data_summary(processed_data)
        
        # 保存文件
        file_path = self.uploads_path / f"{file_id}.csv"
        processed_data.to_csv(file_path, index=False)
        
        # 创建文件记录（确保JSON可序列化）
        file_record = {
            "file_id": file_id,
            "filename": filename,
            "user_id": user_id,
            "upload_time": datetime.now().isoformat(),
            "file_path": str(file_path),
            "file_size": os.path.getsize(file_path),
            "data_summary": self._make_json_serializable(data_summary),
            "row_count": len(processed_data),
            "column_count": len(processed_data.columns),
            "columns": list(processed_data.columns)
        }
        
        # 注册文件
        self.file_registry[file_id] = file_record
        await self._save_file_registry()
        
        self.logger.info(f"CSV file uploaded successfully: {filename} -> {file_id}")
        
        return {
            "file_id": file_id,
            "filename": filename,
            "summary": data_summary,
            "message": "File uploaded and processed successfully"
        }
    
    async def _preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """数据预处理"""
        processed_df = df.copy()
        
        # 基础清理
        # 1. 处理缺失值
        for col in processed_df.columns:
            if processed_df[col].dtype in ['float64', 'int64']:
                # 数值列：用中位数填充
                processed_df[col].fillna(processed_df[col].median(), inplace=True)
            else:
                # 字符串列：用众数填充
                processed_df[col].fillna(processed_df[col].mode().iloc[0] if not processed_df[col].mode().empty else 'Unknown', inplace=True)
        
        # 2. 数据类型优化
        for col in processed_df.columns:
            if processed_df[col].dtype == 'object':
                try:
                    # 尝试转换为数值类型
                    processed_df[col] = pd.to_numeric(processed_df[col], errors='ignore')
                except:
                    pass
                    
                try:
                    # 尝试转换为日期类型
                    processed_df[col] = pd.to_datetime(processed_df[col], errors='ignore')
                except:
                    pass
        
        # 3. 移除完全重复的行
        processed_df.drop_duplicates(inplace=True)
        
        return processed_df
    
    async def _generate_data_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """生成数据摘要"""
        summary = {
            "basic_info": {
                "row_count": len(df),
                "column_count": len(df.columns),
                "columns": list(df.columns),
                "data_types": df.dtypes.astype(str).to_dict()
            },
            "statistics": {},
            "preview": self._make_json_serializable(df.head(5).to_dict('records'))
        }
        
        # 为数值列生成统计信息
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        for col in numeric_columns:
            summary["statistics"][col] = {
                "mean": float(df[col].mean()),
                "std": float(df[col].std()),
                "min": float(df[col].min()),
                "max": float(df[col].max()),
                "null_count": int(df[col].isnull().sum())
            }
        
        # 为分类列生成统计信息
        categorical_columns = df.select_dtypes(include=['object']).columns
        for col in categorical_columns:
            unique_values = df[col].unique()
            summary["statistics"][col] = {
                "unique_count": len(unique_values),
                "top_values": df[col].value_counts().head(5).to_dict(),
                "null_count": int(df[col].isnull().sum())
            }
        
        return summary
    
    async def _get_file_info(self, file_id: str) -> Dict[str, Any]:
        """获取文件信息"""
        if file_id not in self.file_registry:
            raise ValueError(f"File not found: {file_id}")
        
        return self.file_registry[file_id]
    
    async def _list_user_files(self, user_id: str) -> List[Dict[str, Any]]:
        """列出用户文件"""
        user_files = []
        for file_id, record in self.file_registry.items():
            if record.get("user_id") == user_id:
                user_files.append({
                    "file_id": file_id,
                    "filename": record["filename"],
                    "upload_time": record["upload_time"],
                    "row_count": record["row_count"],
                    "column_count": record["column_count"]
                })
        
        return sorted(user_files, key=lambda x: x["upload_time"], reverse=True)
    
    async def _delete_file(self, file_id: str, user_id: str) -> Dict[str, Any]:
        """删除文件"""
        if file_id not in self.file_registry:
            raise ValueError(f"File not found: {file_id}")
        
        record = self.file_registry[file_id]
        if record.get("user_id") != user_id:
            raise ValueError("Permission denied: file does not belong to user")
        
        # 删除物理文件
        file_path = Path(record["file_path"])
        if file_path.exists():
            file_path.unlink()
        
        # 从注册表中移除
        del self.file_registry[file_id]
        await self._save_file_registry()
        
        return {"message": f"File {file_id} deleted successfully"}
    
    async def _load_file_registry(self):
        """加载文件注册表"""
        registry_path = self.cache_path / "file_registry.json"
        if registry_path.exists():
            try:
                with open(registry_path, 'r') as f:
                    self.file_registry = json.load(f)
                self.logger.info(f"Loaded {len(self.file_registry)} files from registry")
            except Exception as e:
                self.logger.error(f"Failed to load file registry: {e}")
                self.file_registry = {}
        else:
            self.file_registry = {}
    
    async def _save_file_registry(self):
        """保存文件注册表"""
        registry_path = self.cache_path / "file_registry.json"
        try:
            with open(registry_path, 'w') as f:
                json.dump(self.file_registry, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to save file registry: {e}")
    
    def get_capabilities(self) -> List[str]:
        """返回智能体能力列表"""
        return self.capabilities
    
    def _make_json_serializable(self, obj):
        """确保对象可以JSON序列化"""
        if isinstance(obj, dict):
            return {k: self._make_json_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._make_json_serializable(item) for item in obj]
        elif hasattr(obj, 'isoformat'):  # datetime objects
            return obj.isoformat()
        elif hasattr(obj, 'item'):  # numpy objects
            return obj.item()
        elif pd.isna(obj):  # pandas NaN
            return None
        else:
            try:
                import json
                json.dumps(obj)  # 测试是否可序列化
                return obj
            except (TypeError, ValueError):
                return str(obj)  # 转为字符串