#!/usr/bin/env python3
"""
Check Docker container Swap usage
"""

import subprocess
import json
import os
from datetime import datetime


def check_system_swap():
    """Check system-level swap usage"""
    try:
        result = subprocess.run(['free', '-h'], capture_output=True, text=True)
        if result.returncode == 0:
            print("System memory and Swap usage:")
            print(result.stdout)
        else:
            print("Error unable to get system memory information")
    except FileNotFoundError:
        print("Error 'free' command not available (maybe macOS)")
        # macOS alternative
        try:
            result = subprocess.run(
                ['vm_stat'], capture_output=True, text=True)
            if result.returncode == 0:
                print("macOS virtual memory stats:")
                print(result.stdout)
        except:
            print("Error unable to get memory stats")


def check_docker_container_memory():
    """Check detailed memory usage of Docker containers"""
    try:
        # Get list of running containers
        result = subprocess.run(['docker', 'ps', '--format', '{{.Names}}'],
                                capture_output=True, text=True)

        if result.returncode != 0:
            print("Error unable to get Docker container list")
            return

        containers = [name.strip()
                      for name in result.stdout.split('\n') if name.strip()]

        if not containers:
            print("No running Docker containers")
            return

        print(f"\nChecking {len(containers)} running containers:")

        for container in containers:
            print(f"\nContainer: {container}")

            # Get container memory stats
            try:
                result = subprocess.run([
                    'docker', 'exec', container, 'cat', '/proc/meminfo'
                ], capture_output=True, text=True, timeout=5)

                if result.returncode == 0:
                    meminfo = result.stdout

                    # Parse key memory metrics
                    lines = meminfo.split('\n')
                    memory_stats = {}

                    for line in lines:
                        if ':' in line:
                            key, value = line.split(':', 1)
                            key = key.strip()
                            value = value.strip()

                            if key in ['MemTotal', 'MemFree', 'MemAvailable', 'SwapTotal', 'SwapFree']:
                                memory_stats[key] = value

                    # Show key metrics
                    print(f"  MemTotal: {memory_stats.get('MemTotal', 'N/A')}")
                    print(
                        f"  MemAvailable: {memory_stats.get('MemAvailable', 'N/A')}")
                    print(
                        f"  SwapTotal: {memory_stats.get('SwapTotal', 'N/A')}")
                    print(f"  SwapFree: {memory_stats.get('SwapFree', 'N/A')}")

                    # Calculate Swap usage
                    if 'SwapTotal' in memory_stats and 'SwapFree' in memory_stats:
                        try:
                            swap_total = int(
                                memory_stats['SwapTotal'].split()[0])
                            swap_free = int(
                                memory_stats['SwapFree'].split()[0])
                            swap_used = swap_total - swap_free

                            if swap_total > 0:
                                swap_percent = (swap_used / swap_total) * 100
                                print(
                                    f"  Swap used: {swap_used} kB ({swap_percent:.1f}%)")

                                if swap_percent > 50:
                                    print(
                                        "  Warning high Swap usage, may affect performance!")
                                elif swap_percent > 10:
                                    print(
                                        "  Note medium Swap usage, monitor advised")
                                else:
                                    print("  OK Swap usage is normal")
                            else:
                                print("  OK container has no Swap configured")
                        except:
                            print("  Cannot parse Swap usage")

                else:
                    print(
                        f"  Error unable to get container memory info: {result.stderr}")

            except subprocess.TimeoutExpired:
                print(
                    f"  Timeout getting memory info for container {container}")
            except Exception as e:
                print(f"  Error while checking container {container}: {e}")

    except Exception as e:
        print(f"Error checking Docker container memory: {e}")


def check_docker_stats():
    """Get Docker statistics"""
    try:
        result = subprocess.run([
            'docker', 'stats', '--no-stream', '--format',
            'table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}'
        ], capture_output=True, text=True, timeout=10)

        if result.returncode == 0:
            print("\nDocker container resource usage overview:")
            print(result.stdout)
        else:
            print(f"Error failed to get Docker stats: {result.stderr}")

    except Exception as e:
        print(f"Error running docker stats: {e}")


def provide_swap_recommendations():
    """Provide Swap optimization recommendations"""
    print("\nSwap optimization recommendations:")
    print("="*50)

    print("\nIf high Swap usage is found:")
    print("1. Increase Docker Desktop memory allocation")
    print("2. Set larger memory limits for containers")
    print("3. Optimize application memory usage")
    print("4. Consider upgrading physical memory")

    print("\nConfigure in docker-compose.yml:")
    print("""
services:
  your-app:
    deploy:
      resources:
        limits:
          memory: 4G        # increase memory limit
        reservations:
          memory: 1G        # guarantee minimum memory
    mem_swappiness: 10      # reduce swap tendency (0-100)
    memswap_limit: 4G       # disable swap (set equal to memory)
""")

    print("\nPerformance optimization:")
    print("- Web apps: recommend disabling swap (memswap_limit = memory)")
    print("- Data processing: moderate swap usage is acceptable")
    print("- Databases: strongly recommend disabling swap")


def main():
    print("Docker Swap usage check")
    print("="*50)
    print(f"Check time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Check system-level swap
    check_system_swap()

    # Check Docker stats
    check_docker_stats()

    # Check container detailed memory info
    check_docker_container_memory()

    # Provide optimization recommendations
    provide_swap_recommendations()

    print("\n" + "="*50)
    print("Check completed")


if __name__ == "__main__":
    main()
