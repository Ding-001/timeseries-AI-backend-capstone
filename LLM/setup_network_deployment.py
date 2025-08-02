#!/usr/bin/env python3
"""
网络部署配置 - 让MacBook M3通过网络访问台式机GPU LLM
支持非局域网访问的多种方案
"""

import subprocess
import json
import os
import socket
import requests
from typing import Dict, Any

class NetworkDeploymentSetup:
    def __init__(self):
        self.desktop_ip = self.get_local_ip()
        self.ollama_port = 11434
        self.fastapi_port = 8000
        
    def get_local_ip(self) -> str:
        """获取本机IP地址"""
        try:
            # 连接到外部服务器来获取本机IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"
    
    def check_ollama_status(self) -> Dict[str, Any]:
        """检查Ollama服务状态"""
        try:
            response = requests.get(f"http://localhost:{self.ollama_port}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get('models', [])
                return {
                    "status": "running",
                    "models": [m['name'] for m in models],
                    "model_count": len(models)
                }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def setup_local_network_access(self):
        """配置局域网访问"""
        print("🌐 配置局域网访问...")
        print(f"台式机IP: {self.desktop_ip}")
        
        # 检查防火墙
        print("\n🔥 检查防火墙设置:")
        try:
            # 检查ufw状态
            result = subprocess.run(['ufw', 'status'], capture_output=True, text=True)
            print(f"UFW状态: {result.stdout}")
            
            if "Status: active" in result.stdout:
                print("⚠️  防火墙启用，需要开放端口:")
                print(f"   sudo ufw allow {self.ollama_port}")
                print(f"   sudo ufw allow {self.fastapi_port}")
        except Exception as e:
            print(f"防火墙检查失败: {e}")
        
        # 生成局域网访问配置
        config = {
            "desktop_ip": self.desktop_ip,
            "ollama_endpoint": f"http://{self.desktop_ip}:{self.ollama_port}",
            "api_endpoint": f"http://{self.desktop_ip}:{self.fastapi_port}",
            "usage": {
                "macbook_config": f"OLLAMA_HOST=http://{self.desktop_ip}:{self.ollama_port}",
                "api_test": f"curl http://{self.desktop_ip}:{self.fastapi_port}/health"
            }
        }
        
        with open("network_config_local.json", "w") as f:
            json.dump(config, f, indent=2)
        
        print(f"\n✅ 局域网配置已保存到 network_config_local.json")
        return config
    
    def setup_ngrok_tunnel(self):
        """配置ngrok隧道用于非局域网访问"""
        print("\n🚇 配置ngrok隧道...")
        
        # 检查ngrok是否安装
        try:
            result = subprocess.run(['ngrok', 'version'], capture_output=True, text=True)
            print(f"Ngrok版本: {result.stdout.strip()}")
        except FileNotFoundError:
            print("❌ ngrok未安装，正在下载...")
            self.install_ngrok()
        
        # 生成ngrok配置
        ngrok_config = f"""
version: '2'
authtoken: YOUR_NGROK_TOKEN  # 需要在 https://ngrok.com 注册获取
tunnels:
  ollama:
    addr: {self.ollama_port}
    proto: http
    region: ap  # 亚太区域
  fastapi:
    addr: {self.fastapi_port}
    proto: http
    region: ap
"""
        
        # 保存ngrok配置
        ngrok_config_path = os.path.expanduser("~/.ngrok2/ngrok.yml")
        os.makedirs(os.path.dirname(ngrok_config_path), exist_ok=True)
        
        print(f"📝 Ngrok配置文件路径: {ngrok_config_path}")
        print("⚠️  请手动编辑添加你的authtoken")
        
        # 生成启动脚本
        start_script = """#!/bin/bash
echo "🚇 启动ngrok隧道..."

# 启动Ollama隧道
ngrok http 11434 --region=ap --subdomain=your-ollama-tunnel &
OLLAMA_PID=$!

# 启动FastAPI隧道  
ngrok http 8000 --region=ap --subdomain=your-api-tunnel &
API_PID=$!

echo "✅ 隧道已启动"
echo "Ollama PID: $OLLAMA_PID"
echo "API PID: $API_PID"

# 等待隧道建立
sleep 5

# 获取公网URL
echo "🌍 获取公网URL..."
curl -s http://localhost:4040/api/tunnels | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    for tunnel in data['tunnels']:
        print(f\"{tunnel['name']}: {tunnel['public_url']}\")
except:
    print('请访问 http://localhost:4040 查看隧道状态')
"

echo "按Ctrl+C停止隧道"
wait
"""
        
        with open("start_ngrok_tunnels.sh", "w") as f:
            f.write(start_script)
        
        subprocess.run(['chmod', '+x', 'start_ngrok_tunnels.sh'])
        
        return {
            "method": "ngrok",
            "config_file": ngrok_config_path,
            "start_script": "./start_ngrok_tunnels.sh",
            "web_ui": "http://localhost:4040",
            "requirements": [
                "1. 注册ngrok账号: https://ngrok.com",
                "2. 获取authtoken并添加到配置文件",
                "3. 运行 ./start_ngrok_tunnels.sh"
            ]
        }
    
    def install_ngrok(self):
        """安装ngrok"""
        print("📥 下载ngrok...")
        try:
            # 下载ngrok
            subprocess.run([
                'wget', 
                'https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.tgz',
                '-O', 'ngrok.tgz'
            ], check=True)
            
            # 解压
            subprocess.run(['tar', 'xvf', 'ngrok.tgz'], check=True)
            
            # 移动到PATH
            subprocess.run(['sudo', 'mv', 'ngrok', '/usr/local/bin/'], check=True)
            
            print("✅ ngrok安装完成")
        except Exception as e:
            print(f"❌ ngrok安装失败: {e}")
    
    def setup_cloudflare_tunnel(self):
        """配置Cloudflare Tunnel (免费替代方案)"""
        print("\n☁️  配置Cloudflare Tunnel...")
        
        config = {
            "method": "cloudflare",
            "steps": [
                "1. 安装cloudflared: https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/install-and-setup/installation/",
                "2. 登录: cloudflared tunnel login", 
                "3. 创建隧道: cloudflared tunnel create gpu-llm",
                "4. 配置路由: cloudflared tunnel route dns gpu-llm gpu-llm.your-domain.com",
                f"5. 运行隧道: cloudflared tunnel run --hello-world gpu-llm"
            ],
            "config_example": f"""
tunnel: YOUR_TUNNEL_ID
credentials-file: /home/{os.getenv('USER')}/.cloudflared/YOUR_TUNNEL_ID.json

ingress:
  - hostname: ollama.your-domain.com
    service: http://localhost:{self.ollama_port}
  - hostname: api.your-domain.com  
    service: http://localhost:{self.fastapi_port}
  - service: http_status:404
"""
        }
        
        return config
    
    def generate_deployment_guide(self):
        """生成完整部署指南"""
        guide = f"""
# 🚀 GPU LLM网络部署指南

## 当前状态
- 台式机IP: {self.desktop_ip}
- Ollama端口: {self.ollama_port}
- FastAPI端口: {self.fastapi_port}

## 方案1: 局域网访问 (推荐)
如果MacBook和台式机在同一路由器下:

```bash
# 在MacBook上设置环境变量
export OLLAMA_HOST=http://{self.desktop_ip}:{self.ollama_port}

# 测试连接
curl http://{self.desktop_ip}:{self.ollama_port}/api/tags
curl http://{self.desktop_ip}:{self.fastapi_port}/health
```

## 方案2: Ngrok隧道 (跨网络)
适用于不同网络的设备:

1. 注册ngrok: https://ngrok.com
2. 获取authtoken
3. 运行: `./start_ngrok_tunnels.sh`
4. 在MacBook上使用ngrok提供的公网URL

## 方案3: Cloudflare Tunnel (免费)
适用于有域名的情况:

1. 安装cloudflared
2. 创建隧道绑定域名
3. 通过自定义域名访问

## 防火墙配置
```bash
sudo ufw allow {self.ollama_port}
sudo ufw allow {self.fastapi_port}
```

## MacBook客户端配置
```python
# Python客户端示例
import requests

# 使用局域网IP (方案1)
OLLAMA_HOST = "http://{self.desktop_ip}:{self.ollama_port}"

# 或使用ngrok URL (方案2) 
# OLLAMA_HOST = "https://your-tunnel.ngrok-free.app"

# 测试连接
response = requests.get(f"{{OLLAMA_HOST}}/api/tags")
print(response.json())
```

## 性能对比
- **局域网**: 延迟最低 (~1-5ms)
- **Ngrok**: 中等延迟 (~50-200ms) 
- **Cloudflare**: 较低延迟 (~20-100ms)

推荐优先使用局域网，如果不在同一网络则使用Cloudflare Tunnel。
"""
        
        with open("NETWORK_DEPLOYMENT_GUIDE.md", "w") as f:
            f.write(guide)
        
        print("📖 部署指南已保存到 NETWORK_DEPLOYMENT_GUIDE.md")

def main():
    setup = NetworkDeploymentSetup()
    
    print("🔧 网络部署配置向导")
    print("=" * 50)
    
    # 检查Ollama状态
    ollama_status = setup.check_ollama_status()
    print(f"📊 Ollama状态: {ollama_status}")
    
    # 配置局域网访问
    local_config = setup.setup_local_network_access()
    
    # 配置ngrok隧道
    ngrok_config = setup.setup_ngrok_tunnel()
    
    # 配置Cloudflare隧道信息
    cf_config = setup.setup_cloudflare_tunnel()
    
    # 生成部署指南
    setup.generate_deployment_guide()
    
    print("\n🎯 配置完成!")
    print("请查看 NETWORK_DEPLOYMENT_GUIDE.md 了解详细部署步骤")

if __name__ == "__main__":
    main()