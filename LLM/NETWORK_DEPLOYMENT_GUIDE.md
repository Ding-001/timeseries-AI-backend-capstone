
# 🚀 GPU LLM网络部署指南

## 当前状态
- 台式机IP: 192.168.1.106
- Ollama端口: 11434
- FastAPI端口: 8000

## 方案1: 局域网访问 (推荐)
如果MacBook和台式机在同一路由器下:

```bash
# 在MacBook上设置环境变量
export OLLAMA_HOST=http://192.168.1.106:11434

# 测试连接
curl http://192.168.1.106:11434/api/tags
curl http://192.168.1.106:8000/health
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
sudo ufw allow 11434
sudo ufw allow 8000
```

## MacBook客户端配置
```python
# Python客户端示例
import requests

# 使用局域网IP (方案1)
OLLAMA_HOST = "http://192.168.1.106:11434"

# 或使用ngrok URL (方案2) 
# OLLAMA_HOST = "https://your-tunnel.ngrok-free.app"

# 测试连接
response = requests.get(f"{OLLAMA_HOST}/api/tags")
print(response.json())
```

## 性能对比
- **局域网**: 延迟最低 (~1-5ms)
- **Ngrok**: 中等延迟 (~50-200ms) 
- **Cloudflare**: 较低延迟 (~20-100ms)

推荐优先使用局域网，如果不在同一网络则使用Cloudflare Tunnel。
