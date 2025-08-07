"""
简单HTTP服务器 - 不依赖FastAPI
"""

import json
import asyncio
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.insight_engine import InsightEngine
from app.agents.data_manager import DataManagerAgent
from app.services.model_manager import ModelManager

# 全局数据管理器实例
global_data_manager = None

async def get_data_manager():
    """获取全局数据管理器实例"""
    global global_data_manager
    if global_data_manager is None:
        model_manager = ModelManager()
        global_data_manager = DataManagerAgent(model_manager)
        await global_data_manager._initialize_agent()
    return global_data_manager

class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy"}).encode())
        elif self.path == '/files':
            # 列出用户文件
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                data_manager = loop.run_until_complete(get_data_manager())
                
                files = loop.run_until_complete(data_manager._list_user_files("default_user"))
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"files": files}).encode())
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_POST(self):
        if self.path == '/upload':
            # CSV文件上传
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
                csv_content = data.get('csv_content', '')
                filename = data.get('filename', 'data.csv')
                
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                data_manager = loop.run_until_complete(get_data_manager())
                
                # 上传文件
                upload_data = {
                    'file_content': csv_content,
                    'filename': filename,
                    'user_id': 'default_user'
                }
                
                result = loop.run_until_complete(data_manager._handle_csv_upload(upload_data))
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())
                
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
                
        elif self.path == '/analyze':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                request_data = json.loads(post_data.decode('utf-8'))
                
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                # 检查是否是文件ID分析
                if 'file_id' in request_data:
                    # 基于文件ID的分析
                    data_manager = loop.run_until_complete(get_data_manager())
                    
                    file_info = loop.run_until_complete(data_manager._get_file_info(request_data['file_id']))
                    
                    # 从文件摘要中提取数据进行分析
                    preview_data = file_info['data_summary']['preview']
                    
                    # 转换为分析格式
                    analysis_data = {}
                    for row in preview_data:
                        for key, value in row.items():
                            if isinstance(value, (int, float)):
                                if key not in analysis_data:
                                    analysis_data[key] = []
                                analysis_data[key].append(value)
                    
                    engine = InsightEngine()
                    insights = loop.run_until_complete(engine.generate_deep_insights(analysis_data))
                    
                else:
                    # 直接数据分析
                    engine = InsightEngine()
                    insights = loop.run_until_complete(engine.generate_deep_insights(request_data))
                
                result = []
                for insight in insights:
                    result.append({
                        "type": insight.type,
                        "title": insight.title,
                        "insight": insight.insight,
                        "confidence": insight.confidence_score,
                        "recommendations": insight.recommendations
                    })
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"insights": result, "status": "success"}).encode())
                
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')  
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
                
        elif self.path == '/chat':
            # 对话式分析
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                request_data = json.loads(post_data.decode('utf-8'))
                message = request_data.get('message', '')
                file_id = request_data.get('file_id', None)
                
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                # 简单的聊天逻辑
                response_text = loop.run_until_complete(self._handle_chat(message, file_id))
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "response": response_text,
                    "status": "success"
                }).encode())
                
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
                
        else:
            self.send_response(404)
            self.end_headers()
    
    async def _handle_chat(self, message: str, file_id: str = None):
        """处理聊天消息"""
        try:
            # 检查是否是数据分析相关问题
            analysis_keywords = ['temperature', 'humidity', 'co2', 'occupancy', 'analyze', 'data', 'insight', 
                                '温度', '湿度', '二氧化碳', '人数', '分析', '数据', '洞察', '环境', '质量']
            
            if any(keyword in message.lower() for keyword in analysis_keywords):
                if file_id:
                    # 基于文件的分析
                    data_manager = await get_data_manager()
                    
                    file_info = await data_manager._get_file_info(file_id)
                    preview_data = file_info['data_summary']['preview']
                    
                    # 转换数据格式
                    analysis_data = {}
                    for row in preview_data:
                        for key, value in row.items():
                            if isinstance(value, (int, float)):
                                if key not in analysis_data:
                                    analysis_data[key] = []
                                analysis_data[key].append(value)
                    
                    # 生成洞察
                    engine = InsightEngine()
                    insights = await engine.generate_deep_insights(analysis_data)
                    
                    # 格式化回复
                    if insights:
                        response = f"基于您的数据文件分析，我发现了{len(insights)}个关键洞察:\n\n"
                        for i, insight in enumerate(insights, 1):
                            response += f"{i}. **{insight.title}**\n"
                            response += f"   {insight.insight}\n"
                            if insight.recommendations:
                                response += f"   建议: {', '.join(insight.recommendations)}\n\n"
                        return response
                    else:
                        return "抱歉，无法从您的数据中生成有效的洞察分析。"
                else:
                    return "请先上传数据文件，然后我可以帮您分析。您可以使用 /upload 接口上传CSV文件。"
            
            # 通用回复
            elif "hello" in message.lower() or "hi" in message.lower():
                return "您好！我是智能环境数据分析助手。我可以帮您分析温度、湿度、CO2和人员密度等环境数据。请上传CSV文件或询问相关问题。"
            
            elif "help" in message.lower():
                return """我可以帮您进行环境数据分析！

功能：
• 上传CSV文件进行分析
• 分析温度、湿度、CO2、人员密度
• 生成智能洞察和建议
• 对话式查询分析结果

使用方法：
1. 先通过 /upload 上传CSV文件
2. 使用 /chat 与我对话分析数据"""
            
            else:
                return f"我理解您说的是: '{message}'。我专门处理环境数据分析，请告诉我您想分析什么数据，或者询问 'help' 了解更多功能。"
                
        except Exception as e:
            return f"处理您的消息时出现错误: {str(e)}"

if __name__ == "__main__":
    server = HTTPServer(('localhost', 8001), SimpleHandler)
    print("🚀 Simple server running on http://localhost:8001")
    print("  GET  /health - health check")
    print("  GET  /files - list uploaded files")
    print("  POST /upload - upload CSV file") 
    print("  POST /analyze - data analysis (direct or file_id)")
    print("  POST /chat - conversational analysis")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped")