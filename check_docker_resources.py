#!/usr/bin/env python3
"""
Docker resource usage check script
Compare Docker displayed resource usage with actual physical machine resource usage
"""

import subprocess
import json
import psutil
import time
from datetime import datetime

def get_docker_stats():
    """Get Docker container resource usage"""
    try:
        result = subprocess.run(
            ['docker', 'stats', '--no-stream', '--format', 
             'table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}\t{{.NetIO}}\t{{.BlockIO}}'],
            capture_output=True, text=True, timeout=10
        )
        
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) > 1:  # Skip header line
                print("Docker container resource usage:")
                print(lines[0])  # Print header
                for line in lines[1:]:
                    print(line)
                return lines[1:]
        else:
            print(f"Docker stats command failed: {result.stderr}")
            return []
    except subprocess.TimeoutExpired:
        print("Docker stats command timeout")
        return []
    except FileNotFoundError:
        print("Docker command not found, please ensure Docker is installed and running")
        return []

def get_system_resources():
    """Get system resource usage"""
    # CPU usage
    cpu_percent = psutil.cpu_percent(interval=1)
    cpu_count = psutil.cpu_count()
    
    # Memory usage
    memory = psutil.virtual_memory()
    memory_used_gb = memory.used / (1024**3)
    memory_total_gb = memory.total / (1024**3)
    memory_percent = memory.percent
    
    # Disk usage
    disk = psutil.disk_usage('/')
    disk_used_gb = disk.used / (1024**3)
    disk_total_gb = disk.total / (1024**3)
    disk_percent = (disk.used / disk.total) * 100
    
    print("\nActual system resource usage:")
    print(f"  CPU usage: {cpu_percent:.1f}% ({cpu_count} cores)")
    print(f"  Memory usage: {memory_used_gb:.1f}GB / {memory_total_gb:.1f}GB ({memory_percent:.1f}%)")
    print(f"  Disk usage: {disk_used_gb:.1f}GB / {disk_total_gb:.1f}GB ({disk_percent:.1f}%)")
    
    return {
        'cpu_percent': cpu_percent,
        'cpu_count': cpu_count,
        'memory_used_gb': memory_used_gb,
        'memory_total_gb': memory_total_gb,
        'memory_percent': memory_percent,
        'disk_used_gb': disk_used_gb,
        'disk_total_gb': disk_total_gb,
        'disk_percent': disk_percent
    }

def get_docker_desktop_resources():
    """Get Docker Desktop resource allocation"""
    try:
        # Try to get resource limits from Docker Desktop configuration
        result = subprocess.run(['docker', 'system', 'info', '--format', 'json'], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            info = json.loads(result.stdout)
            
            # Get configuration from Docker system information
            cpus = info.get('NCPU', 'N/A')
            memory_bytes = info.get('MemTotal', 0)
            memory_gb = memory_bytes / (1024**3) if memory_bytes else 0
            
            print(f"\nDocker Desktop resource allocation:")
            print(f"  Allocated CPU cores: {cpus}")
            print(f"  Allocated memory: {memory_gb:.1f}GB")
            
            return {'cpus': cpus, 'memory_gb': memory_gb}
        else:
            print("Unable to get Docker system information")
            return {}
            
    except Exception as e:
        print(f"Failed to get Docker Desktop resource information: {e}")
        return {}

def analyze_resource_usage():
    """Analyze resource usage and provide recommendations"""
    print("="*60)
    print("Docker resource usage analysis")
    print("="*60)
    
    # Get various resource information
    docker_stats = get_docker_stats()
    system_resources = get_system_resources()
    docker_resources = get_docker_desktop_resources()
    
    print("\nAnalysis and recommendations:")
    
    # Analyze CPU usage
    if system_resources['cpu_percent'] < 30:
        print("OK CPU usage is normal, system resources are sufficient")
    elif system_resources['cpu_percent'] < 70:
        print("Warning CPU usage is moderate, consider optimization")
    else:
        print("High CPU usage, suggest checking container configuration")
    
    # Analyze memory usage
    if system_resources['memory_percent'] < 70:
        print("OK memory usage is normal")
        if docker_resources.get('memory_gb', 0) < 4:
            print("Suggest increasing Docker Desktop memory allocation to 4-8GB")
    else:
        print("Warning memory usage is high, consider optimizing container memory limits")
    
    # Analyze number of Docker containers
    if len(docker_stats) > 10:
        print("Warning too many running containers, consider stopping unnecessary services")
    
    print("\nOptimization tips:")
    print("1. Adjust Docker Desktop resource allocation (Settings → Resources)")
    print("2. Set reasonable resource limits for containers (memory & CPU limits)")
    print("3. Use docker-compose.resource-optimized.yml configuration")
    print("4. Periodically clean unused Docker images and containers")
    
    return {
        'docker_stats': docker_stats,
        'system_resources': system_resources,
        'docker_resources': docker_resources,
        'timestamp': datetime.now().isoformat()
    }

def monitor_resources(duration_minutes=5):
    """Continuously monitor resource usage"""
    print(f"\nStart monitoring for {duration_minutes} minutes...")
    
    start_time = time.time()
    end_time = start_time + (duration_minutes * 60)
    
    samples = []
    
    while time.time() < end_time:
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Resource snapshot:")
        sample = analyze_resource_usage()
        samples.append(sample)
        
        time.sleep(30)  # sample every 30 seconds
    
    print(f"\nMonitoring finished, collected {len(samples)} samples")
    return samples

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Docker resource usage check')
    parser.add_argument('--monitor', type=int, metavar='MINUTES', 
                       help='Continuously monitor for given minutes')
    
    args = parser.parse_args()
    
    if args.monitor:
        samples = monitor_resources(args.monitor)
        
        # Save monitoring results
        with open(f'docker_resource_monitor_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json', 'w') as f:
            json.dump(samples, f, indent=2, default=str)
        print("Monitoring results saved to file")
    else:
        analyze_resource_usage()
    
    print("\n" + "="*60)