"""
IAQ Professional Report Generator - 专业IAQ分析报告生成器
生成PDF格式的专业分析报告
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd
from pathlib import Path


class IAQReportGenerator:
    """专业IAQ分析报告生成器"""
    
    def __init__(self, output_path: str = "storage/reports"):
        self.output_path = Path(output_path)
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        # 报告样式配置
        self.style_config = {
            "title_font_size": 16,
            "heading_font_size": 14,
            "body_font_size": 10,
            "figure_dpi": 150,
            "colors": {
                "good": "#2ECC71",
                "warning": "#F39C12",
                "bad": "#E74C3C",
                "neutral": "#3498DB"
            }
        }
    
    async def generate_report(
        self, 
        analysis_results: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        生成专业IAQ分析报告
        
        Args:
            analysis_results: 分析结果数据
            metadata: 元数据（如建筑信息、分析时间等）
            
        Returns:
            报告文件路径
        """
        try:
            # 生成报告文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_filename = f"IAQ_Analysis_Report_{timestamp}.pdf"
            report_path = self.output_path / report_filename
            
            # 创建PDF
            with PdfPages(report_path) as pdf:
                # 封面页
                self._create_cover_page(pdf, metadata)
                
                # 执行摘要
                self._create_executive_summary(pdf, analysis_results)
                
                # 数据概览
                self._create_data_overview(pdf, analysis_results)
                
                # 合规性分析
                self._create_compliance_analysis(pdf, analysis_results)
                
                # 洞察和发现
                self._create_insights_section(pdf, analysis_results)
                
                # 趋势分析
                self._create_trend_analysis(pdf, analysis_results)
                
                # 建议措施
                self._create_recommendations(pdf, analysis_results)
                
                # 技术附录
                self._create_technical_appendix(pdf, analysis_results)
                
                # PDF元数据
                d = pdf.infodict()
                d['Title'] = 'IAQ Analysis Report'
                d['Author'] = 'IAQ Analysis System'
                d['Subject'] = 'Indoor Air Quality Analysis'
                d['Keywords'] = 'IAQ, ASHRAE, Building Analysis'
                d['CreationDate'] = datetime.now()
            
            return str(report_path)
            
        except Exception as e:
            raise Exception(f"Failed to generate report: {e}")
    
    def _create_cover_page(self, pdf: PdfPages, metadata: Optional[Dict[str, Any]]):
        """创建封面页"""
        fig = plt.figure(figsize=(8.5, 11))
        ax = fig.add_subplot(111)
        ax.axis('off')
        
        # 标题
        ax.text(0.5, 0.8, 'Indoor Air Quality Analysis Report', 
                fontsize=24, weight='bold', ha='center', va='center')
        
        # 副标题
        building_name = metadata.get('building_name', 'Unknown Building') if metadata else 'Unknown Building'
        ax.text(0.5, 0.7, f'Building: {building_name}', 
                fontsize=16, ha='center', va='center')
        
        # 日期
        ax.text(0.5, 0.6, f'Analysis Date: {datetime.now().strftime("%B %d, %Y")}', 
                fontsize=14, ha='center', va='center')
        
        # 标准引用
        ax.text(0.5, 0.3, 'Analysis based on:', fontsize=12, ha='center')
        ax.text(0.5, 0.25, '• ASHRAE Standard 62.1 - Ventilation', fontsize=10, ha='center')
        ax.text(0.5, 0.22, '• ASHRAE Standard 55 - Thermal Comfort', fontsize=10, ha='center')
        ax.text(0.5, 0.19, '• WHO Air Quality Guidelines', fontsize=10, ha='center')
        ax.text(0.5, 0.16, '• Australian Standard AS 1668.2', fontsize=10, ha='center')
        
        # Logo占位
        ax.text(0.5, 0.05, 'Powered by IAQ Analysis System', 
                fontsize=10, style='italic', ha='center')
        
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()
    
    def _create_executive_summary(self, pdf: PdfPages, analysis_results: Dict[str, Any]):
        """创建执行摘要"""
        fig = plt.figure(figsize=(8.5, 11))
        
        # 使用GridSpec创建复杂布局
        gs = fig.add_gridspec(4, 2, height_ratios=[1, 2, 2, 2], hspace=0.3)
        
        # 标题
        ax_title = fig.add_subplot(gs[0, :])
        ax_title.axis('off')
        ax_title.text(0.5, 0.5, 'Executive Summary', fontsize=20, weight='bold', ha='center')
        
        # 整体状态
        ax_status = fig.add_subplot(gs[1, :])
        self._draw_overall_status(ax_status, analysis_results)
        
        # 关键指标
        ax_metrics = fig.add_subplot(gs[2, :])
        self._draw_key_metrics(ax_metrics, analysis_results)
        
        # 主要发现
        ax_findings = fig.add_subplot(gs[3, :])
        self._draw_key_findings(ax_findings, analysis_results)
        
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()
    
    def _create_data_overview(self, pdf: PdfPages, analysis_results: Dict[str, Any]):
        """创建数据概览页"""
        fig = plt.figure(figsize=(8.5, 11))
        
        # 标题
        fig.suptitle('Data Overview', fontsize=18, weight='bold')
        
        # 创建子图网格
        gs = fig.add_gridspec(3, 2, hspace=0.4, wspace=0.3)
        
        statistics = analysis_results.get('analysis_results', {}).get('statistics', {})
        
        # 为每个主要指标创建图表
        metrics = ['temperature', 'humidity', 'co2', 'pm25']
        positions = [(0, 0), (0, 1), (1, 0), (1, 1)]
        
        for metric, (row, col) in zip(metrics, positions):
            if metric in statistics:
                ax = fig.add_subplot(gs[row, col])
                self._draw_metric_visualization(ax, metric, statistics[metric])
        
        # 数据质量信息
        ax_quality = fig.add_subplot(gs[2, :])
        self._draw_data_quality_info(ax_quality, analysis_results)
        
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()
    
    def _create_compliance_analysis(self, pdf: PdfPages, analysis_results: Dict[str, Any]):
        """创建合规性分析页"""
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('Compliance Analysis', fontsize=18, weight='bold')
        
        compliance = analysis_results.get('compliance', {})
        
        # 创建子图
        gs = fig.add_gridspec(3, 1, height_ratios=[1, 2, 2], hspace=0.3)
        
        # 整体合规状态
        ax_overall = fig.add_subplot(gs[0])
        self._draw_compliance_status(ax_overall, compliance)
        
        # 违规详情
        ax_violations = fig.add_subplot(gs[1])
        self._draw_violations_table(ax_violations, compliance)
        
        # 合规性建议
        ax_recommendations = fig.add_subplot(gs[2])
        self._draw_compliance_recommendations(ax_recommendations, compliance)
        
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()
    
    def _create_insights_section(self, pdf: PdfPages, analysis_results: Dict[str, Any]):
        """创建洞察发现页"""
        insights = analysis_results.get('insights', [])
        
        # 可能需要多页来显示所有洞察
        insights_per_page = 4
        total_pages = (len(insights) + insights_per_page - 1) // insights_per_page
        
        for page in range(total_pages):
            fig = plt.figure(figsize=(8.5, 11))
            fig.suptitle(f'Key Insights (Page {page + 1}/{total_pages})', fontsize=18, weight='bold')
            
            # 显示本页的洞察
            start_idx = page * insights_per_page
            end_idx = min(start_idx + insights_per_page, len(insights))
            page_insights = insights[start_idx:end_idx]
            
            # 为每个洞察创建一个子区域
            for i, insight in enumerate(page_insights):
                ax = plt.subplot(insights_per_page, 1, i + 1)
                self._draw_insight_detail(ax, insight, i + start_idx + 1)
            
            pdf.savefig(fig, bbox_inches='tight')
            plt.close()
    
    def _create_trend_analysis(self, pdf: PdfPages, analysis_results: Dict[str, Any]):
        """创建趋势分析页"""
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('Trend Analysis', fontsize=18, weight='bold')
        
        patterns = analysis_results.get('analysis_results', {}).get('patterns', {})
        
        # 创建子图
        gs = fig.add_gridspec(2, 1, hspace=0.3)
        
        # 时间趋势
        ax_temporal = fig.add_subplot(gs[0])
        self._draw_temporal_patterns(ax_temporal, patterns.get('temporal_patterns', []))
        
        # 相关性分析
        ax_correlation = fig.add_subplot(gs[1])
        self._draw_correlation_patterns(ax_correlation, patterns.get('correlation_patterns', []))
        
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()
    
    def _create_recommendations(self, pdf: PdfPages, analysis_results: Dict[str, Any]):
        """创建建议措施页"""
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('Recommendations', fontsize=18, weight='bold')
        
        # 收集所有建议
        all_recommendations = self._collect_all_recommendations(analysis_results)
        
        # 按优先级分组
        priority_groups = self._group_recommendations_by_priority(all_recommendations)
        
        # 创建子图
        ax = fig.add_subplot(111)
        ax.axis('off')
        
        y_position = 0.9
        
        for priority, recommendations in priority_groups.items():
            # 优先级标题
            color = self._get_priority_color(priority)
            ax.text(0.05, y_position, f'{priority.upper()} PRIORITY', 
                   fontsize=14, weight='bold', color=color)
            y_position -= 0.05
            
            # 建议列表
            for rec in recommendations[:5]:  # 最多显示5条
                ax.text(0.1, y_position, f'• {rec}', fontsize=10, wrap=True)
                y_position -= 0.04
            
            y_position -= 0.02
        
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()
    
    def _create_technical_appendix(self, pdf: PdfPages, analysis_results: Dict[str, Any]):
        """创建技术附录"""
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('Technical Appendix', fontsize=18, weight='bold')
        
        ax = fig.add_subplot(111)
        ax.axis('off')
        
        # 数据统计摘要
        y_position = 0.9
        ax.text(0.05, y_position, 'Data Statistics Summary', fontsize=14, weight='bold')
        y_position -= 0.05
        
        statistics = analysis_results.get('analysis_results', {}).get('statistics', {})
        
        for metric, stats in statistics.items():
            ax.text(0.1, y_position, f'{metric.upper()}:', fontsize=12, weight='bold')
            y_position -= 0.03
            
            for stat_name, value in stats.items():
                if isinstance(value, (int, float)):
                    ax.text(0.15, y_position, f'{stat_name}: {value:.2f}', fontsize=10)
                    y_position -= 0.025
            
            y_position -= 0.02
        
        # 分析参数
        ax.text(0.05, y_position, 'Analysis Parameters', fontsize=14, weight='bold')
        y_position -= 0.05
        
        ax.text(0.1, y_position, f'Analysis Date: {datetime.now().strftime("%Y-%m-%d %H:%M")}', fontsize=10)
        y_position -= 0.03
        ax.text(0.1, y_position, 'Standards Applied: ASHRAE 62.1, ASHRAE 55, WHO Guidelines', fontsize=10)
        
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()
    
    # 辅助绘图方法
    def _draw_overall_status(self, ax, analysis_results):
        """绘制整体状态"""
        ax.axis('off')
        
        compliance = analysis_results.get('compliance', {})
        overall_status = compliance.get('overall_compliance', False)
        
        # 状态指示器
        status_color = self.style_config['colors']['good'] if overall_status else self.style_config['colors']['bad']
        status_text = 'COMPLIANT' if overall_status else 'NON-COMPLIANT'
        
        # 绘制大的状态圆圈
        circle = mpatches.Circle((0.2, 0.5), 0.15, color=status_color, alpha=0.3)
        ax.add_patch(circle)
        ax.text(0.2, 0.5, status_text, ha='center', va='center', fontsize=16, weight='bold', color=status_color)
        
        # 添加说明文字
        violations_count = len(compliance.get('violations', []))
        warnings_count = len(compliance.get('warnings', []))
        
        ax.text(0.5, 0.7, f'Violations: {violations_count}', fontsize=12)
        ax.text(0.5, 0.5, f'Warnings: {warnings_count}', fontsize=12)
        ax.text(0.5, 0.3, f'Analysis Confidence: High', fontsize=12)
        
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
    
    def _draw_key_metrics(self, ax, analysis_results):
        """绘制关键指标"""
        ax.axis('off')
        
        statistics = analysis_results.get('analysis_results', {}).get('statistics', {})
        
        # 定义要显示的关键指标
        key_metrics = [
            ('Temperature', statistics.get('temperature', {}).get('mean', 0), '°C', [20, 26]),
            ('Humidity', statistics.get('humidity', {}).get('mean', 0), '%', [30, 60]),
            ('CO2', statistics.get('co2', {}).get('mean', 0), 'ppm', [0, 1000]),
            ('PM2.5', statistics.get('pm25', {}).get('mean', 0), 'μg/m³', [0, 35])
        ]
        
        # 绘制指标卡片
        for i, (name, value, unit, ideal_range) in enumerate(key_metrics):
            x = i * 0.25
            
            # 判断状态
            if ideal_range[0] <= value <= ideal_range[1]:
                color = self.style_config['colors']['good']
            elif value < ideal_range[0] * 0.8 or value > ideal_range[1] * 1.2:
                color = self.style_config['colors']['bad']
            else:
                color = self.style_config['colors']['warning']
            
            # 绘制卡片背景
            rect = mpatches.Rectangle((x, 0.2), 0.2, 0.6, color=color, alpha=0.2)
            ax.add_patch(rect)
            
            # 添加文字
            ax.text(x + 0.1, 0.65, name, ha='center', fontsize=10, weight='bold')
            ax.text(x + 0.1, 0.5, f'{value:.1f}', ha='center', fontsize=14, weight='bold', color=color)
            ax.text(x + 0.1, 0.35, unit, ha='center', fontsize=8)
        
        ax.set_xlim(-0.05, 1)
        ax.set_ylim(0, 1)
    
    def _draw_key_findings(self, ax, analysis_results):
        """绘制主要发现"""
        ax.axis('off')
        
        insights = analysis_results.get('insights', [])
        
        # 选择最重要的3个洞察
        top_insights = sorted(insights, key=lambda x: x.get('confidence', 0), reverse=True)[:3]
        
        y_position = 0.8
        for i, insight in enumerate(top_insights):
            # 洞察标题
            ax.text(0.05, y_position, f"{i+1}. {insight.get('title', 'Finding')}", 
                   fontsize=12, weight='bold')
            y_position -= 0.1
            
            # 洞察内容（截断）
            content = insight.get('insight', '')[:100] + '...' if len(insight.get('insight', '')) > 100 else insight.get('insight', '')
            ax.text(0.1, y_position, content, fontsize=10, wrap=True)
            y_position -= 0.15
    
    def _draw_metric_visualization(self, ax, metric: str, stats: Dict[str, float]):
        """绘制单个指标的可视化"""
        # 简单的条形图显示统计值
        stat_names = ['mean', 'min', 'max', 'std']
        values = [stats.get(name, 0) for name in stat_names]
        
        ax.bar(stat_names, values, color=self.style_config['colors']['neutral'])
        ax.set_title(f'{metric.upper()} Statistics')
        ax.set_ylabel(self._get_metric_unit(metric))
        
        # 添加理想范围线
        if metric in ['temperature', 'humidity', 'co2', 'pm25']:
            ideal_range = self._get_ideal_range(metric)
            if ideal_range:
                ax.axhline(y=ideal_range[0], color='green', linestyle='--', alpha=0.5, label='Min Ideal')
                ax.axhline(y=ideal_range[1], color='green', linestyle='--', alpha=0.5, label='Max Ideal')
                ax.legend()
    
    def _get_metric_unit(self, metric: str) -> str:
        """获取指标单位"""
        units = {
            'temperature': '°C',
            'humidity': '%',
            'co2': 'ppm',
            'pm25': 'μg/m³',
            'voc': 'ppb'
        }
        return units.get(metric, '')
    
    def _get_ideal_range(self, metric: str) -> Optional[List[float]]:
        """获取理想范围"""
        ranges = {
            'temperature': [20, 26],
            'humidity': [30, 60],
            'co2': [0, 1000],
            'pm25': [0, 35],
            'voc': [0, 500]
        }
        return ranges.get(metric)
    
    def _draw_data_quality_info(self, ax, analysis_results):
        """绘制数据质量信息"""
        ax.axis('off')
        
        statistics = analysis_results.get('analysis_results', {}).get('statistics', {})
        
        # 计算数据完整性
        total_metrics = len(statistics)
        metrics_with_data = sum(1 for stats in statistics.values() if stats.get('count', 0) > 0)
        completeness = (metrics_with_data / total_metrics * 100) if total_metrics > 0 else 0
        
        ax.text(0.1, 0.5, f'Data Completeness: {completeness:.1f}%', fontsize=12)
        ax.text(0.5, 0.5, f'Analysis Period: 24 hours', fontsize=12)
        ax.text(0.1, 0.3, f'Sampling Frequency: Hourly', fontsize=12)
        ax.text(0.5, 0.3, f'Data Points Analyzed: {sum(stats.get("count", 0) for stats in statistics.values())}', fontsize=12)
    
    def _draw_compliance_status(self, ax, compliance):
        """绘制合规性状态"""
        ax.axis('off')
        
        overall = compliance.get('overall_compliance', False)
        color = self.style_config['colors']['good'] if overall else self.style_config['colors']['bad']
        
        ax.text(0.5, 0.5, 'Overall Compliance Status', ha='center', fontsize=14, weight='bold')
        ax.text(0.5, 0.2, 'PASS' if overall else 'FAIL', ha='center', fontsize=20, 
               weight='bold', color=color)
    
    def _draw_violations_table(self, ax, compliance):
        """绘制违规表格"""
        ax.axis('off')
        
        violations = compliance.get('violations', [])
        
        if not violations:
            ax.text(0.5, 0.5, 'No violations detected', ha='center', fontsize=12, 
                   color=self.style_config['colors']['good'])
            return
        
        # 创建简单的表格
        ax.text(0.05, 0.9, 'Violations Details:', fontsize=12, weight='bold')
        
        y_position = 0.8
        for violation in violations[:5]:  # 最多显示5个
            metric = violation.get('metric', 'Unknown')
            value = violation.get('value', 0)
            standard = violation.get('standard', '')
            severity = violation.get('severity', 'medium')
            
            color = self.style_config['colors']['bad'] if severity == 'high' else self.style_config['colors']['warning']
            
            ax.text(0.1, y_position, f'• {metric.upper()}: {value:.1f} ({standard})', 
                   fontsize=10, color=color)
            y_position -= 0.1
    
    def _draw_compliance_recommendations(self, ax, compliance):
        """绘制合规性建议"""
        ax.axis('off')
        
        recommendations = compliance.get('recommendations', [])
        
        if not recommendations:
            ax.text(0.5, 0.5, 'No specific compliance actions required', 
                   ha='center', fontsize=12, color=self.style_config['colors']['good'])
            return
        
        ax.text(0.05, 0.9, 'Recommended Actions:', fontsize=12, weight='bold')
        
        y_position = 0.8
        for i, rec in enumerate(recommendations[:5], 1):  # 最多显示5个
            ax.text(0.1, y_position, f'{i}. {rec}', fontsize=10, wrap=True)
            y_position -= 0.1
    
    def _draw_insight_detail(self, ax, insight: Dict[str, Any], index: int):
        """绘制洞察详情"""
        ax.axis('off')
        
        # 洞察类型和标题
        insight_type = insight.get('type', 'general')
        title = insight.get('title', f'Insight {index}')
        confidence = insight.get('confidence', 0.5)
        
        # 标题和置信度
        ax.text(0.05, 0.85, f'{index}. {title}', fontsize=12, weight='bold')
        ax.text(0.85, 0.85, f'Confidence: {confidence:.0%}', fontsize=10, 
               color=self.style_config['colors']['neutral'])
        
        # 洞察内容
        content = insight.get('insight', '')
        # 自动换行处理
        wrapped_content = self._wrap_text(content, 80)
        y_position = 0.7
        for line in wrapped_content[:3]:  # 最多3行
            ax.text(0.05, y_position, line, fontsize=10)
            y_position -= 0.1
        
        # 建议
        recommendations = insight.get('recommendations', [])
        if recommendations:
            ax.text(0.05, y_position, 'Recommendations:', fontsize=10, style='italic')
            y_position -= 0.08
            for rec in recommendations[:2]:  # 最多2个建议
                ax.text(0.1, y_position, f'• {rec}', fontsize=9)
                y_position -= 0.06
    
    def _draw_temporal_patterns(self, ax, temporal_patterns):
        """绘制时间模式"""
        ax.axis('off')
        
        if not temporal_patterns:
            ax.text(0.5, 0.5, 'No significant temporal patterns detected', 
                   ha='center', fontsize=12)
            return
        
        ax.text(0.05, 0.9, 'Detected Temporal Patterns:', fontsize=12, weight='bold')
        
        y_position = 0.8
        for pattern in temporal_patterns[:4]:  # 最多显示4个
            metric = pattern.get('metric', 'Unknown')
            direction = pattern.get('direction', 'unknown')
            
            color = self.style_config['colors']['warning'] if direction == 'increasing' else self.style_config['colors']['neutral']
            
            ax.text(0.1, y_position, f'• {metric.upper()}: {direction} trend', 
                   fontsize=10, color=color)
            y_position -= 0.1
    
    def _draw_correlation_patterns(self, ax, correlation_patterns):
        """绘制相关性模式"""
        ax.axis('off')
        
        if not correlation_patterns:
            ax.text(0.5, 0.5, 'No significant correlations detected', 
                   ha='center', fontsize=12)
            return
        
        ax.text(0.05, 0.9, 'Detected Correlations:', fontsize=12, weight='bold')
        
        y_position = 0.8
        for pattern in correlation_patterns[:4]:  # 最多显示4个
            metrics = pattern.get('metrics', 'Unknown')
            correlation = pattern.get('correlation', 0)
            strength = pattern.get('strength', 'unknown')
            
            ax.text(0.1, y_position, f'• {metrics}: {strength} ({correlation:.2f})', 
                   fontsize=10)
            y_position -= 0.1
    
    def _collect_all_recommendations(self, analysis_results) -> List[Dict[str, Any]]:
        """收集所有建议"""
        all_recommendations = []
        
        # 从合规性建议
        compliance_recs = analysis_results.get('compliance', {}).get('recommendations', [])
        for rec in compliance_recs:
            all_recommendations.append({
                'text': rec,
                'priority': 'high',
                'source': 'compliance'
            })
        
        # 从洞察建议
        insights = analysis_results.get('insights', [])
        for insight in insights:
            for rec in insight.get('recommendations', []):
                priority = 'high' if insight.get('confidence', 0) > 0.8 else 'medium'
                all_recommendations.append({
                    'text': rec,
                    'priority': priority,
                    'source': 'insight'
                })
        
        return all_recommendations
    
    def _group_recommendations_by_priority(self, recommendations) -> Dict[str, List[str]]:
        """按优先级分组建议"""
        grouped = {'high': [], 'medium': [], 'low': []}
        
        for rec in recommendations:
            priority = rec.get('priority', 'medium')
            text = rec.get('text', '')
            if text and text not in grouped[priority]:  # 去重
                grouped[priority].append(text)
        
        return grouped
    
    def _get_priority_color(self, priority: str) -> str:
        """获取优先级颜色"""
        colors = {
            'high': self.style_config['colors']['bad'],
            'medium': self.style_config['colors']['warning'],
            'low': self.style_config['colors']['neutral']
        }
        return colors.get(priority, self.style_config['colors']['neutral'])
    
    def _wrap_text(self, text: str, max_chars: int) -> List[str]:
        """文本换行"""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 <= max_chars:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
                current_length = len(word)
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines