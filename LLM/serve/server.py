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

# Lazy load model related libraries
model = None
tokenizer = None

app = FastAPI(title="IAQ LLM API", version="1.0.0")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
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
    """Load model (lazy loading)"""
    global model, tokenizer
    
    if model is None:
        print("Loading model...")
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from peft import PeftModel
        
        # Directly load trained complete model
        model_path = "../train/latest_model"  # Automatically use latest trained model
        
        print(f"Loading trained GPT-Neo model: {model_path}")
        
        # Use base model structure but load trained weights
        base_model_path = "../train/gpt-neo-1.3B"
        
        # First load base model to get structure
        model = AutoModelForCausalLM.from_pretrained(
            base_model_path,
            torch_dtype=torch.float16,
            device_map="auto",
            local_files_only=True
        )
        
        # Load trained weights
        try:
            import torch
            state_dict = torch.load(f"{model_path}/pytorch_model.bin", map_location="cpu")
            model.load_state_dict(state_dict, strict=False)
            print("Trained weights loaded successfully")
        except Exception as e:
            print(f"Weight loading failed, using base model: {e}")
        
        # Load tokenizer
        tokenizer = AutoTokenizer.from_pretrained(model_path)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        
        model.eval()
        print("Model loading completed")
    
    return model, tokenizer

def format_messages(messages: List[ChatMessage]) -> str:
    """Format messages for GPT-Neo input"""
    formatted = ""
    system_prompt = "You are an IAQ (Indoor Air Quality) expert assistant. Answer questions about CO2, Temperature, Humidity, and Occupancy data accurately and concisely."
    
    # GPT-Neo simplified format
    formatted += f"System: {system_prompt}\n\n"
    
    # Add conversation history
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
    """Generate response"""
    import torch
    
    model_instance, tokenizer_instance = load_model()
    
    # Encode input
    inputs = tokenizer_instance(prompt, return_tensors="pt").to(model_instance.device)
    
    # Generation parameters
    gen_kwargs = {
        "max_new_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "do_sample": temperature > 0,
        "pad_token_id": tokenizer_instance.eos_token_id,
    }
    
    if stream:
        # Streaming generation
        from transformers import TextIteratorStreamer
        from threading import Thread
        
        streamer = TextIteratorStreamer(
            tokenizer_instance,
            skip_prompt=True,
            skip_special_tokens=True
        )
        gen_kwargs["streamer"] = streamer
        
        # Generate in background thread
        thread = Thread(target=model_instance.generate, args=(inputs.input_ids,), kwargs=gen_kwargs)
        thread.start()
        
        # Stream output
        for text in streamer:
            yield text
        
        thread.join()
    else:
        # Non-streaming generation
        with torch.no_grad():
            outputs = model_instance.generate(inputs.input_ids, **gen_kwargs)
        
        response = tokenizer_instance.decode(outputs[0][len(inputs.input_ids[0]):], skip_special_tokens=True)
        yield response

@app.get("/")
async def root():
    """Root path"""
    return {
        "message": "IAQ LLM API Server",
        "docs": "/docs",
        "openai_compatible": True
    }

@app.get("/v1/models", response_model=ModelList)
async def list_models():
    """List available models"""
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
    """Chat completion interface (OpenAI compatible)"""
    try:
        # Format input
        prompt = format_messages(request.messages)
        
        if request.stream:
            # Streaming response
            async def stream_generator():
                chunk_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
                
                # Send initial chunk
                yield f"data: {json.dumps({'id': chunk_id, 'object': 'chat.completion.chunk', 'created': int(time.time()), 'model': request.model, 'choices': [{'index': 0, 'delta': {'role': 'assistant'}, 'finish_reason': None}]})}\n\n"
                
                # Generate content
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
                
                # Send end chunk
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
            # Non-streaming response
            full_response = ""
            async for text in generate_completion(
                prompt,
                request.temperature,
                request.max_tokens,
                request.top_p,
                False
            ):
                full_response += text
            
            # Calculate token count (simplified)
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
    """Health check"""
    return {"status": "healthy", "model_loaded": model is not None}

if __name__ == "__main__":
    # Preload model (optional)
    print("Starting API server...")
    load_model()
    
    # Start service
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8090,
        log_level="info"
    )