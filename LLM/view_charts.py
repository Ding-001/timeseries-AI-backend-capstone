#!/usr/bin/env python3
"""
简单的图表查看器
"""

import os
from pathlib import Path

def list_generated_charts():
    """列出生成的图表"""
    charts_dir = Path("storage/charts")
    
    if not charts_dir.exists():
        print("❌ Charts directory not found")
        return
    
    charts = list(charts_dir.glob("*.png"))
    charts.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    print(f"📈 Generated Charts ({len(charts)} total):")
    print("=" * 40)
    
    for i, chart in enumerate(charts[:10], 1):  # 显示最新的10个
        stat = chart.stat()
        size_kb = stat.st_size // 1024
        mtime = chart.stat().st_mtime
        
        print(f"{i:2d}. {chart.name}")
        print(f"    Size: {size_kb}KB")
        print(f"    Full path: {chart.absolute()}")
        print()
    
    if len(charts) > 10:
        print(f"... and {len(charts) - 10} more charts")
    
    print("💡 To view a chart:")
    print("   • Use image viewer: eog storage/charts/filename.png")
    print("   • Or copy to desktop and open with image viewer")

if __name__ == "__main__":
    list_generated_charts()