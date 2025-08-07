#!/usr/bin/env python3
"""
检查Docker容器的Swap使用情况
"""

import subprocess
import json
import os
from datetime import datetime

def check_system_swap():
    """检查系统级别的swap使用情况"""
    try:
        result = subprocess.run(['free', '-h'], capture_output=True, text=True)
        if result.returncode == 0:
            print("🖥️  系统内存和Swap使用情况:")
            print(result.stdout)
        else:
            print("❌ 无法获取系统内存信息")
    except FileNotFoundError:
        print("❌ free命令不可用 (可能是macOS系统)")
        # macOS替代方案
        try:
            result = subprocess.run(['vm_stat'], capture_output=True, text=True)
            if result.returncode == 0:
                print("🖥️  macOS虚拟内存统计:")
                print(result.stdout)
        except:
            print("❌ 无法获取内存统计信息")

def check_docker_container_memory():
    """检查Docker容器的详细内存使用"""
    try:
        # 获取运行中的容器列表
        result = subprocess.run(['docker', 'ps', '--format', '{{.Names}}'], 
                              capture_output=True, text=True)
        
        if result.returncode != 0:
            print("❌ 无法获取Docker容器列表")
            return
        
        containers = [name.strip() for name in result.stdout.split('\n') if name.strip()]
        
        if not containers:
            print("📭 没有运行中的Docker容器")
            return
        
        print(f"\n🐳 检查 {len(containers)} 个运行中的容器:")
        
        for container in containers:
            print(f"\n📦 容器: {container}")
            
            # 获取容器的内存统计
            try:
                result = subprocess.run([
                    'docker', 'exec', container, 'cat', '/proc/meminfo'
                ], capture_output=True, text=True, timeout=5)
                
                if result.returncode == 0:
                    meminfo = result.stdout
                    
                    # 解析关键内存指标
                    lines = meminfo.split('\n')
                    memory_stats = {}
                    
                    for line in lines:
                        if ':' in line:
                            key, value = line.split(':', 1)
                            key = key.strip()
                            value = value.strip()
                            
                            if key in ['MemTotal', 'MemFree', 'MemAvailable', 'SwapTotal', 'SwapFree']:
                                memory_stats[key] = value
                    
                    # 显示关键指标
                    print(f"  总内存: {memory_stats.get('MemTotal', 'N/A')}")
                    print(f"  可用内存: {memory_stats.get('MemAvailable', 'N/A')}")
                    print(f"  Swap总量: {memory_stats.get('SwapTotal', 'N/A')}")
                    print(f"  Swap可用: {memory_stats.get('SwapFree', 'N/A')}")
                    
                    # 计算Swap使用情况
                    if 'SwapTotal' in memory_stats and 'SwapFree' in memory_stats:
                        try:
                            swap_total = int(memory_stats['SwapTotal'].split()[0])
                            swap_free = int(memory_stats['SwapFree'].split()[0])
                            swap_used = swap_total - swap_free
                            
                            if swap_total > 0:
                                swap_percent = (swap_used / swap_total) * 100
                                print(f"  🔄 Swap使用: {swap_used} kB ({swap_percent:.1f}%)")
                                
                                if swap_percent > 50:
                                    print("  ⚠️  Swap使用率较高，可能影响性能!")
                                elif swap_percent > 10:
                                    print("  💡 Swap使用率中等，建议监控")
                                else:
                                    print("  ✅ Swap使用率正常")
                            else:
                                print("  ✅ 该容器没有配置Swap")
                        except:
                            print("  ❓ 无法解析Swap使用情况")
                
                else:
                    print(f"  ❌ 无法获取容器内存信息: {result.stderr}")
                    
            except subprocess.TimeoutExpired:
                print(f"  ⏱️  获取容器 {container} 内存信息超时")
            except Exception as e:
                print(f"  ❌ 检查容器 {container} 时出错: {e}")
    
    except Exception as e:
        print(f"❌ 检查Docker容器内存时出错: {e}")

def check_docker_stats():
    """获取Docker统计信息"""
    try:
        result = subprocess.run([
            'docker', 'stats', '--no-stream', '--format', 
            'table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("\n📊 Docker容器资源使用概览:")
            print(result.stdout)
        else:
            print(f"❌ 获取Docker统计信息失败: {result.stderr}")
    
    except Exception as e:
        print(f"❌ 运行docker stats时出错: {e}")

def provide_swap_recommendations():
    """提供Swap优化建议"""
    print("\n💡 Swap优化建议:")
    print("="*50)
    
    print("\n🔧 如果发现Swap使用率高:")
    print("1. 增加Docker Desktop内存分配")
    print("2. 为容器设置更大的内存限制")
    print("3. 优化应用程序内存使用")
    print("4. 考虑升级物理内存")
    
    print("\n⚙️  在docker-compose.yml中配置:")
    print("""
services:
  your-app:
    deploy:
      resources:
        limits:
          memory: 4G        # 增加内存限制
        reservations:
          memory: 1G        # 保证最小内存
    mem_swappiness: 10      # 降低swap倾向 (0-100)
    memswap_limit: 4G       # 禁用swap (设为等于memory)
""")
    
    print("\n🚀 性能优化:")
    print("- Web应用: 建议禁用swap (memswap_limit = memory)")
    print("- 数据处理: 可以适度使用swap")
    print("- 数据库: 强烈建议禁用swap")

def main():
    print("🔍 Docker Swap使用情况检查")
    print("="*50)
    print(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 检查系统级别swap
    check_system_swap()
    
    # 检查Docker统计信息
    check_docker_stats()
    
    # 检查容器详细内存信息
    check_docker_container_memory()
    
    # 提supply优化建议
    provide_swap_recommendations()
    
    print("\n" + "="*50)
    print("✅ 检查完成")

if __name__ == "__main__":
    main()