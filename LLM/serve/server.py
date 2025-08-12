#!/usr/bin/env python3
"""
OpenAI Compatible API Server
Provides interface completely compatible with OpenAI API
"""
import os
import json
import time
import uuid
from typing import List, Optional, Dict, Any, AsyncGenerator
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import uvicorn
from sse_starlette.sse import EventSourceResponse

# 懒加载模型相关库
model = None
tokenizer = None

app = FastAPI(title="IAQ LLM API", version="1.0.0")

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求/响应模型
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: str = "iaq-model"
    messages: List[ChatMessage]
    temperature: float = 0.7
    max_tokens: Optional[int] = 1024
    stream: bool = False
    top_p: float = 0.95
    n: int = 1
    stop: Optional[List[str]] = None

class ChatChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: str

class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatChoice]
    usage: Usage

class Model(BaseModel):
    id: str
    object: str = "model"
    created: int
    owned_by: str = "iaq-team"

class ModelList(BaseModel):
    object: str = "list"
    data: List[Model]

def load_model():
    """加载模型（懒加载）"""
    global model, tokenizer
    
    if model is None:
        print("Loading model...")
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from peft import PeftModel
        
        # 直接加载训练好的完整模型
        model_path = "../train/latest_model"  # 自动使用最新训练模型
        
        print(f"Loading trained GPT-Neo model: {model_path}")
        
        # 使用基础模型结构但加载训练权重
        base_model_path = "../train/gpt-neo-1.3B"
        
        # 首先加载基础模型获取结构
        model = AutoModelForCausalLM.from_pretrained(
            base_model_path,
            torch_dtype=torch.float16,
            device_map="auto",
            local_files_only=True
        )
        
        # 加载训练权重
        try:
            import torch
            state_dict = torch.load(f"{model_path}/pytorch_model.bin", map_location="cpu")
            model.load_state_dict(state_dict, strict=False)
            print("Trained weights loaded successfully")
        except Exception as e:
            print(f"Weight loading failed, using base model: {e}")
        
        # 加载分词器
        tokenizer = AutoTokenizer.from_pretrained(model_path)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        
        model.eval()
        print("Model loading completed")
    
    return model, tokenizer

def format_messages(messages: List[ChatMessage]) -> str:
    """为GPT-Neo输入格式化消息"""
    formatted = ""
    system_prompt = "You are an IAQ (Indoor Air Quality) expert assistant. Answer questions about CO2, Temperature, Humidity, and Occupancy data accurately and concisely."
    
    # GPT-Neo的简化格式
    formatted += f"System: {system_prompt}\n\n"
    
    # 添加对话历史
    for msg in messages:
        if msg.role == "user":
            formatted += f"Question: {msg.content}\nAnswer:"
        elif msg.role == "assistant":
            formatted += f" {msg.content}\n\n"
    
    return formatted

async def generate_completion(
    prompt: str,
    temperature: float,
    max_tokens: int,
    top_p: float,
    stream: bool
) -> AsyncGenerator[str, None]:
    """生成响应"""
    import torch
    
    model_instance, tokenizer_instance = load_model()
    
    # 编码输入
    inputs = tokenizer_instance(prompt, return_tensors="pt").to(model_instance.device)
    
    # 生成参数
    gen_kwargs = {
        "max_new_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "do_sample": temperature > 0,
        "pad_token_id": tokenizer_instance.eos_token_id,
    }
    
    if stream:
        # 流式生成
        from transformers import TextIteratorStreamer
        from threading import Thread
        
        streamer = TextIteratorStreamer(
            tokenizer_instance,
            skip_prompt=True,
            skip_special_tokens=True
        )
        gen_kwargs["streamer"] = streamer
        
        # 在后台线程中生成
        thread = Thread(target=model_instance.generate, args=(inputs.input_ids,), kwargs=gen_kwargs)
        thread.start()
        
        # 流输出
        for text in streamer:
            yield text
        
        thread.join()
    else:
        # 非流式生成
        with torch.no_grad():
            outputs = model_instance.generate(inputs.input_ids, **gen_kwargs)
        
        response = tokenizer_instance.decode(outputs[0][len(inputs.input_ids[0]):], skip_special_tokens=True)
        yield response

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "IAQ LLM API Server",
        "docs": "/docs",
        "openai_compatible": True
    }

@app.get("/v1/models", response_model=ModelList)
async def list_models():
    """列出可用模型"""
    return ModelList(
        data=[
            Model(
                id="iaq-model",
                created=int(time.time())
            )
        ]
    )

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    """聊天完成接口（OpenAI兼容）"""
    try:
        # 格式化输入
        prompt = format_messages(request.messages)
        
        if request.stream:
            # 流式响应
            async def stream_generator():
                chunk_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
                
                # 发送初始块
                yield f"data: {json.dumps({'id': chunk_id, 'object': 'chat.completion.chunk', 'created': int(time.time()), 'model': request.model, 'choices': [{'index': 0, 'delta': {'role': 'assistant'}, 'finish_reason': None}]})}\n\n"
                
                # 生成内容
                full_response = ""
                async for text in generate_completion(
                    prompt,
                    request.temperature,
                    request.max_tokens,
                    request.top_p,
                    True
                ):
                    full_response += text
                    chunk_data = {
                        "id": chunk_id,
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": request.model,
                        "choices": [{
                            "index": 0,
                            "delta": {"content": text},
                            "finish_reason": None
                        }]
                    }
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                
                # 发送结束块
                end_chunk = {
                    "id": chunk_id,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": request.model,
                    "choices": [{
                        "index": 0,
                        "delta": {},
                        "finish_reason": "stop"
                    }]
                }
                yield f"data: {json.dumps(end_chunk)}\n\n"
                yield "data: [DONE]\n\n"
            
            return StreamingResponse(
                stream_generator(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                }
            )
        else:
            # 非流式响应
            full_response = ""
            async for text in generate_completion(
                prompt,
                request.temperature,
                request.max_tokens,
                request.top_p,
                False
            ):
                full_response += text
            
            # 计算令牌数量（简化）
            prompt_tokens = len(prompt.split())
            completion_tokens = len(full_response.split())
            
            return ChatCompletionResponse(
                id=f"chatcmpl-{uuid.uuid4().hex[:8]}",
                created=int(time.time()),
                model=request.model,
                choices=[
                    ChatChoice(
                        index=0,
                        message=ChatMessage(role="assistant", content=full_response),
                        finish_reason="stop"
                    )
                ],
                usage=Usage(
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=prompt_tokens + completion_tokens
                )
            )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "model_loaded": model is not None}

if __name__ == "__main__":
    # 预加载模型（可选）
    print("Starting API server...")
    load_model()
    
    # 启动服务
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8090,
        log_level="info"
    )