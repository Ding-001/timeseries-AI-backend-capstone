"""
洞察导向训练数据生成器
专门为生成有趣洞察而设计的训练数据创建工具

设计目标：
1. 教会模型发现意外但可信的模式
2. 产生"原来如此"的惊喜感
3. 保持专业可信度和澳洲本土化
"""

import json
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import argparse
from pathlib import Path
import math

@dataclass
class InsightTemplate:
    """洞察模板数据结构"""
    pattern_type: str
    title_template: str
    insight_template: str
    evidence_patterns: List[str]
    business_impact_template: str
    surprise_level: str
    variables: Dict[str, Tuple[float, float]]  # (min, max) ranges
    australian_context: bool = True

class AustralianIAQInsightGenerator:
    """
    澳洲 IAQ 洞察训练数据生成器
    专注于生成深刻、令人意外但可信的分析洞察
    """
    
    def __init__(self, australian_focus: bool = True):
        self.australian_focus = australian_focus
        self.insight_templates = self._create_insight_templates()
        self.australian_context = self._load_australian_context()
        self.business_multipliers = self._load_business_multipliers()
        
    def _create_insight_templates(self) -> List[InsightTemplate]:
        """创建洞察模板库"""
        templates = []
        
        # 1. 时间悖论模式
        templates.extend([
            InsightTemplate(
                pattern_type="temporal_paradox",
                title_template="The Lunch Hour CO2 Rebound Mystery",
                insight_template="""An intriguing paradox emerges from the building's data: CO2 levels actually spike {rebound_percentage:.1f}% higher at 13:00 compared to pre-lunch levels, despite {occupancy_reduction:.0f}% reduced occupancy during lunch break.

**The Hidden Mechanism:**
During lunch (12:00-13:00), the HVAC system reduces fresh air intake responding to occupancy sensors showing {sensor_reduction:.0f}% fewer people. However, when people return simultaneously, the system experiences a '{response_lag:.0f}-minute response lag' - taking this long to readjust to the sudden occupancy surge.

**Why This Matters:**
- Annual energy waste: ${annual_cost:.0f} AUD from overcorrection cycles
- Post-lunch productivity impact: {productivity_impact:.1f}% reduction in cognitive performance during the 13:00-14:00 period
- Equipment stress: {extra_cycles:.0f} additional compressor cycles daily, reducing lifespan

**The Strategic Insight:**
This reveals that occupancy-based controls, while energy-efficient in theory, create temporal blind spots. The solution isn't more ventilation overall - it's smarter anticipation of occupancy patterns.

**Actionable Solution:**
Implement lunch-time ventilation override that maintains {maintenance_percentage:.0f}% of normal airflow during low occupancy, preventing the accumulation-rebound cycle.""",
                evidence_patterns=[
                    "CO2 spike magnitude: {rebound_percentage:.1f}% above pre-lunch levels",
                    "System response lag: {response_lag:.0f} minutes to reach new equilibrium", 
                    "Pattern frequency: Occurs on {pattern_frequency:.0f}% of weekdays",
                    "Productivity correlation: r=-{productivity_correlation:.2f} with post-lunch performance"
                ],
                business_impact_template="Annual cost: ${annual_cost:.0f} AUD energy waste + ${productivity_cost:.0f} AUD productivity loss = ${total_impact:.0f} AUD total impact",
                surprise_level="high",
                variables={
                    "rebound_percentage": (12, 35),
                    "occupancy_reduction": (45, 70),
                    "sensor_reduction": (40, 65),
                    "response_lag": (8, 18),
                    "annual_cost": (2500, 8000),
                    "productivity_impact": (3, 9),
                    "extra_cycles": (8, 25),
                    "maintenance_percentage": (40, 60),
                    "pattern_frequency": (65, 85),
                    "productivity_correlation": (0.45, 0.75),
                    "productivity_cost": (4000, 12000),
                    "total_impact": (6500, 20000)
                }
            ),
            
            InsightTemplate(
                pattern_type="temporal_pattern",
                title_template="The Tuesday Temperature Phenomenon",
                insight_template="""Tuesday consistently demonstrates {temp_variance:.1f}°C higher temperature variance than other weekdays - a pattern that reveals fascinating organizational behavior dynamics.

**Root Cause Discovery:**
Analysis correlates this with {meeting_increase:.0f}% increased meeting room utilization on Tuesdays. Monday's strategic planning sessions and catch-up meetings cascade into Tuesday execution phases, creating concentrated heat loads in conference spaces that ripple through the building's thermal balance.

**The Cascade Effects:**
- Neighboring zones overcompensate: +{overcooling_percentage:.0f}% cooling energy to maintain setpoints
- Thermal comfort complaints peak: {complaint_ratio:.1f}:1 ratio compared to other weekdays
- HVAC efficiency drops: {efficiency_loss:.0f}% harder work to maintain target temperatures
- Peak demand timing shifts: Normal 15:00 peak extends to {extended_peak_time}

**The Business Psychology Connection:**
This reveals how organizational workflow patterns (Monday planning → Tuesday execution) create measurable environmental signatures. Most building managers never connect meeting culture dynamics to energy consumption patterns.

**The Strategic Opportunity:**
Tuesday-specific HVAC scheduling could reduce weekly energy consumption by {energy_savings:.1f}% - a behavioral solution to what appears to be a technical challenge.

**Implementation Strategy:**
Pre-cool meeting rooms by {precool_amount:.1f}°C starting at {precool_time} on Tuesdays, and increase base building airflow by {airflow_increase:.0f}% during 10:00-16:00 to handle the collaboration surge.""",
                evidence_patterns=[
                    "Temperature variance differential: {temp_variance:.1f}°C higher on Tuesdays",
                    "Meeting room utilization spike: {meeting_increase:.0f}% above weekday average",
                    "Energy efficiency penalty: {efficiency_loss:.0f}% increased HVAC work",
                    "Complaint pattern correlation: {complaint_ratio:.1f}:1 vs other days"
                ],
                business_impact_template="Weekly optimization potential: {energy_savings:.1f}% energy reduction = ${weekly_savings:.0f} AUD weekly savings",
                surprise_level="medium_high",
                variables={
                    "temp_variance": (1.2, 2.8),
                    "meeting_increase": (25, 50),
                    "overcooling_percentage": (12, 25),
                    "complaint_ratio": (2.2, 4.5),
                    "efficiency_loss": (8, 20),
                    "extended_peak_time": ("16:30", "17:15"),
                    "energy_savings": (3.5, 8.2),
                    "precool_amount": (1.0, 2.5),
                    "precool_time": ("09:30", "10:00"),
                    "airflow_increase": (15, 30),
                    "weekly_savings": (180, 520)
                }
            )
        ])
        
        # 2. 意外相关性模式
        templates.extend([
            InsightTemplate(
                pattern_type="surprising_correlation",
                title_template="The Weather-Productivity Nexus: How Clouds Reshape Indoor Behavior",
                insight_template="""A remarkable correlation emerges: indoor CO2 levels rise {co2_increase:.1f}% faster on overcast days compared to sunny days, despite identical occupancy schedules and HVAC programming.

**The Psychological Mechanism:**
On cloudy days, people unconsciously migrate toward well-lit areas - near windows, under brighter fixtures, or in naturally illuminated zones. This creates {density_increase:.0f}% higher occupancy density in these preferred areas, leading to localized air quality hotspots that wouldn't occur under uniform distribution.

**Quantified Impact Analysis:**
- Productivity metrics decline {productivity_drop:.1f}% on overcast days (measured via keystroke analysis and task completion rates)
- Localized CO2 peaks reach {co2_peak:.0f} ppm in clustering zones vs {co2_normal:.0f} ppm under distributed occupancy
- Annual impact: {cloudy_days:.0f} overcast days × ${daily_productivity_cost:.0f} AUD daily productivity loss = ${annual_productivity_impact:.0f} AUD

**The Hidden Psychology Factor:**
This discovery illustrates how subconscious responses to natural light availability create measurable environmental and economic consequences. Traditional building management assumes uniform occupancy distribution, completely missing these weather-driven behavioral clustering patterns.

**Strategic Response Framework:**
Implement weather-responsive lighting and air distribution systems that create multiple attractive zones during overcast conditions, naturally distributing occupancy and maintaining uniform air quality across the workspace.

**Implementation Approach:**
- Weather API integration for morning lighting pre-adjustment
- Dynamic task lighting to create {attractive_zones:.0f} distributed focus areas on cloudy days
- Targeted air mixing increase of {air_mixing_boost:.0f}% in traditional clustering zones
- Real-time occupancy redistribution through environmental cues""",
                evidence_patterns=[
                    "CO2 accumulation rate increase: {co2_increase:.1f}% on overcast vs sunny days",
                    "Occupancy clustering factor: {density_increase:.0f}% higher density in preferred zones",
                    "Productivity correlation: r=-{productivity_correlation:.2f} with cloud cover index",
                    "Pattern consistency: Observed on {pattern_consistency:.0f}% of monitored cloudy days"
                ],
                business_impact_template="Annual productivity impact: ${annual_productivity_impact:.0f} AUD + ${air_quality_costs:.0f} AUD air quality management = ${total_weather_impact:.0f} AUD total weather-related costs",
                surprise_level="very_high",
                variables={
                    "co2_increase": (15, 28),
                    "density_increase": (35, 65),
                    "productivity_drop": (4, 9),
                    "co2_peak": (950, 1200),
                    "co2_normal": (650, 800),
                    "cloudy_days": (80, 120),
                    "daily_productivity_cost": (145, 280),
                    "annual_productivity_impact": (11600, 33600),
                    "attractive_zones": (3, 6),
                    "air_mixing_boost": (20, 40),
                    "productivity_correlation": (0.55, 0.78),
                    "pattern_consistency": (72, 88),
                    "air_quality_costs": (3500, 8500),
                    "total_weather_impact": (15100, 42100)
                }
            ),
            
            InsightTemplate(
                pattern_type="predictive_correlation",
                title_template="Humidity's Hidden Prophecy: The Equipment Failure Oracle",
                insight_template="""Historical analysis reveals an extraordinary predictive pattern: HVAC maintenance calls increase by {failure_increase:.0f}% within {lead_time_weeks:.0f} weeks after humidity levels exceed {humidity_threshold:.0f}% for more than {duration_threshold:.0f} consecutive hours.

**The Invisible Mechanism:**
Brief humidity spikes cause micro-condensation in electrical components, control circuits, and sensor housings. While not immediately detectable, this moisture creates cumulative degradation that manifests as equipment failures {lead_time_days:.0f} days later - long enough that the humidity cause is never connected to the failure effect.

**Predictive Intelligence Power:**
- Current humidity exposure patterns indicate {risk_level} risk of equipment failures in the next {prediction_window:.0f} days
- Prediction accuracy: {prediction_accuracy:.0f}% based on {analysis_period:.0f} months of correlation analysis
- Early intervention potential: ${maintenance_cost_avoidance:.0f} AUD per prevented failure
- System reliability improvement: {reliability_boost:.0f}% reduction in unexpected downtime

**The Maintenance Revolution:**
This correlation transforms humidity from a simple comfort metric into a powerful predictive maintenance tool. Your building's humidity patterns become an equipment health crystal ball, enabling proactive intervention before failures occur.

**Proactive Implementation Strategy:**
- Install humidity-triggered maintenance alerts at {alert_threshold:.0f}% RH for {alert_duration:.0f}+ hours
- Schedule preventive inspections {inspection_lead_time:.0f} days after significant humidity exposure
- Implement targeted dehumidification during high-risk weather periods
- Develop humidity exposure tracking for all critical HVAC components

**ROI Calculation:**
Prevention of {preventable_failures:.0f} annual equipment failures × ${average_failure_cost:.0f} AUD = ${annual_savings_potential:.0f} AUD potential annual savings vs ${system_cost:.0f} AUD monitoring system cost = {roi_percentage:.0f}% ROI""",
                evidence_patterns=[
                    "Failure rate correlation: {failure_increase:.0f}% increase after humidity exposure",
                    "Predictive lead time: {lead_time_days:.0f} days average between cause and effect",
                    "Prediction accuracy: {prediction_accuracy:.0f}% success rate over {analysis_period:.0f}-month study",
                    "Cost avoidance potential: ${maintenance_cost_avoidance:.0f} AUD per prevented failure"
                ],
                business_impact_template="Annual savings potential: ${annual_savings_potential:.0f} AUD maintenance cost avoidance with {roi_percentage:.0f}% ROI on monitoring investment",
                surprise_level="high",
                variables={
                    "failure_increase": (180, 320),
                    "lead_time_weeks": (2, 4),
                    "humidity_threshold": (62, 68),
                    "duration_threshold": (3, 6),
                    "lead_time_days": (14, 25),
                    "risk_level": ("moderate", "high", "low"),
                    "prediction_window": (21, 35),
                    "prediction_accuracy": (72, 87),
                    "analysis_period": (18, 30),
                    "maintenance_cost_avoidance": (7500, 15000),
                    "reliability_boost": (20, 35),
                    "alert_threshold": (60, 65),
                    "alert_duration": (3, 5),
                    "inspection_lead_time": (10, 18),
                    "preventable_failures": (2, 5),
                    "average_failure_cost": (8500, 18000),
                    "annual_savings_potential": (17000, 90000),
                    "system_cost": (8000, 15000),
                    "roi_percentage": (110, 420)
                }
            )
        ])
        
        # 3. 行为推断模式
        templates.extend([
            InsightTemplate(
                pattern_type="behavioral_inference",
                title_template="The Productivity Pulse: Decoding Work Rhythms Through Air Quality",
                insight_template="""CO2 concentration patterns reveal distinct organizational productivity signatures, transforming environmental monitoring into an unprecedented window into workforce engagement and effectiveness.

**Morning Intensity Biomarkers:**
Morning CO2 rise rates are {morning_steepness:.1f}% steeper on high-output days, indicating people arrive earlier and engage more intensively. This creates measurable environmental footprints of organizational energy - busy teams literally change the air they breathe.

**Collaboration Detection Algorithms:**
Afternoon patterns reveal 'focus clusters' - localized CO2 spikes that track team collaborations and intensive work sessions. These natural productivity biomarkers occur {cluster_frequency:.0f}% more frequently during project delivery phases and {meeting_correlation:.0f}% correlate with successful meeting outcomes.

**The Stress Response Environmental Signature:**
High-pressure periods create distinct patterns: {stress_signature_1} and {stress_signature_2}. These stress indicators appear {stress_lead_time:.0f} hours before traditional productivity metrics show decline.

**Cultural Intelligence Insights:**
{cultural_observation}

**Strategic Applications:**
- **Space Optimization**: Allocate premium zones based on natural collaboration intensity indicators
- **Scheduling Intelligence**: Schedule critical meetings during proven high-engagement environmental periods  
- **Wellness Monitoring**: Use environmental stress signatures as early warning systems
- **Performance Correlation**: Environmental engagement patterns predict project success {prediction_accuracy:.0f}% of the time

**Implementation Framework:**
Create environmental-behavioral dashboards that translate air quality patterns into organizational intelligence, enabling data-driven decisions about workspace design, meeting scheduling, and team management.""",
                evidence_patterns=[
                    "Morning engagement correlation: {morning_steepness:.1f}% steeper CO2 rise on productive days",
                    "Collaboration indicator frequency: {cluster_frequency:.0f}% higher during high-output periods",
                    "Meeting success correlation: {meeting_correlation:.0f}% correlation with focused CO2 patterns",
                    "Predictive accuracy: {prediction_accuracy:.0f}% success rate for project outcome prediction"
                ],
                business_impact_template="Organizational intelligence value: ${space_optimization_value:.0f} AUD space efficiency + ${scheduling_optimization_value:.0f} AUD meeting effectiveness + ${wellness_value:.0f} AUD wellness monitoring = ${total_behavioral_value:.0f} AUD total value",
                surprise_level="medium_high",
                variables={
                    "morning_steepness": (18, 35),
                    "cluster_frequency": (45, 75),
                    "meeting_correlation": (65, 85),
                    "stress_lead_time": (2, 8),
                    "prediction_accuracy": (68, 82),
                    "space_optimization_value": (15000, 35000),
                    "scheduling_optimization_value": (8000, 20000),
                    "wellness_value": (5000, 15000),
                    "total_behavioral_value": (28000, 70000),
                    "stress_signature_1": ("rapid CO2 cycling indicating restlessness", "elevated baseline levels suggesting sustained tension"),
                    "stress_signature_2": ("irregular ventilation patterns from unconscious behavior changes", "micro-clustering as people seek social support"),
                    "cultural_observation": ("This building demonstrates 'early adopter' work patterns - high morning engagement suggests a proactive organizational culture", "The collaboration patterns indicate a consultation-heavy culture with extensive stakeholder engagement", "Environmental signatures suggest a results-driven culture with distinct work intensity cycles")
                }
            )
        ])
        
        # 4. 设备故事模式
        templates.extend([
            InsightTemplate(
                pattern_type="equipment_story",
                title_template="Your HVAC System's Daily Biography: The Performance Journey",
                insight_template="""Your HVAC system reveals distinct 'personality traits' throughout its daily operational cycle, creating a fascinating performance biography that mirrors human energy patterns with surprising precision.

**Morning Vigor Phase (06:00-10:00):**
System response is crisp and efficient - reaching target temperatures in just {morning_response:.0f} minutes. Like a well-rested individual, the equipment performs optimally after its overnight 'recovery' period, with {morning_efficiency:.0f}% peak efficiency ratings.

**Midday Performance Plateau (10:00-14:00):**
Steady, reliable operation with {midday_consistency:.0f}% response time consistency. The system handles standard loads with mechanical confidence, maintaining {midday_accuracy:.1f}°C temperature control accuracy.

**Afternoon Fatigue Syndrome (14:00-18:00):**
Performance gradually degrades by {afternoon_degradation:.1f}% throughout the afternoon, remarkably mirroring human energy patterns. Response times slow from {morning_response:.0f} to {afternoon_response:.0f} minutes, and the system works {afternoon_effort:.0f}% harder to achieve identical results.

**The Biomimetic Pattern Discovery:**
This 'equipment biorhythm' reflects thermal mass saturation, refrigerant temperature variations, and accumulated heat loads that create performance signatures remarkably similar to human fatigue cycles.

**Diagnostic Intelligence Indicators:**
Performance degradation timing reveals specific stress points:
- **{stress_time_1}**: {stress_description_1}
- **{stress_time_2}**: {stress_description_2}  
- **{stress_time_3}**: {stress_description_3}

**Maintenance Intelligence Application:**
{maintenance_insight}

**Optimization Strategy:**
Schedule intensive cooling loads during morning peak performance windows, implement afternoon support strategies (staging, pre-cooling), and time maintenance activities to coincide with natural low-performance periods.""",
                evidence_patterns=[
                    "Morning response efficiency: {morning_response:.0f} minutes vs {afternoon_response:.0f} minutes afternoon",
                    "Daily performance degradation: {afternoon_degradation:.1f}% efficiency loss by end of day",
                    "Biorhythm consistency: Pattern repeats with {pattern_reliability:.0f}% consistency",
                    "Effort increase metric: {afternoon_effort:.0f}% harder work for same results"
                ],
                business_impact_template="Performance optimization potential: {efficiency_improvement:.0f}% efficiency gain through biorhythm-aware operation = ${annual_energy_savings:.0f} AUD annual savings + ${maintenance_optimization:.0f} AUD maintenance timing optimization",
                surprise_level="medium",
                variables={
                    "morning_response": (6, 12),
                    "afternoon_response": (12, 25),
                    "morning_efficiency": (88, 96),
                    "midday_consistency": (82, 91),
                    "midday_accuracy": (0.3, 0.8),
                    "afternoon_degradation": (12, 25),
                    "afternoon_effort": (15, 35),
                    "pattern_reliability": (75, 88),
                    "efficiency_improvement": (8, 18),
                    "annual_energy_savings": (8500, 18000),
                    "maintenance_optimization": (3500, 8500),
                    "stress_time_1": ("14:30", "15:00"),
                    "stress_time_2": ("16:00", "16:30"),
                    "stress_time_3": ("17:30", "18:00"),
                    "stress_description_1": ("Thermal mass reaches saturation point", "Peak solar load combines with accumulated heat"),
                    "stress_description_2": ("Refrigerant return temperature peaks", "Compressor efficiency drops to daily minimum"),
                    "stress_description_3": ("System cycling increases 35% above normal", "Control stability degrades as loads fluctuate"),
                    "maintenance_insight": ("Optimal maintenance timing: 14:00-16:00 stress window provides maximum diagnostic value while equipment is under natural load", "Service during morning peak performance masks developing issues that only appear under afternoon stress", "Equipment biorhythm analysis enables predictive maintenance based on performance degradation timing rather than arbitrary schedules")
                }
            )
        ])
        
        # 5. 经济启示模式
        templates.extend([
            InsightTemplate(
                pattern_type="economic_revelation",
                title_template="The Invisible Cost Iceberg: Hidden Expenses Beneath Your Energy Bill",
                insight_template="""Beyond visible energy costs, environmental data patterns reveal ${hidden_total:.0f} AUD in invisible annual expenses - a substantial cost iceberg hiding beneath the surface of traditional building management accounting.

**The Hidden Cost Excavation:**

**Thermal Discomfort Productivity Penalty:** ${comfort_productivity_cost:.0f} AUD annually
- {comfort_impact_days:.0f} days of suboptimal thermal conditions × {affected_occupants:.0f} people × ${daily_productivity_loss:.0f} AUD per person productivity impact
- Includes reduced cognitive performance, increased errors, and extended task completion times

**Air Quality Cognitive Tax:** ${air_quality_cognitive_cost:.0f} AUD annually  
- CO2-induced focus reduction during {poor_air_hours:.0f} hours annually × {cognitive_hourly_cost:.0f} AUD hourly cognitive performance loss
- Measurable impacts on decision-making quality and creative problem-solving

**Equipment Inefficiency Premium:** ${equipment_inefficiency_cost:.0f} AUD annually
- Suboptimal cycling patterns increasing wear: ${premature_wear_cost:.0f} AUD
- Energy waste from poor control: ${control_waste_cost:.0f} AUD  
- Reactive vs. predictive maintenance premium: ${reactive_premium:.0f} AUD

**Environmental Complaint Handling:** ${complaint_handling_cost:.0f} AUD annually
- {complaint_hours:.0f} hours facility management time × ${hourly_labor_cost:.0f} AUD hourly rate
- Includes investigation time, corrective actions, and follow-up communications

**The Revelation Impact:**
These invisible costs represent {invisible_percentage:.0f}% of your visible energy bill - the hidden iceberg often exceeds the visible tip by substantial margins.

**ROI Transformation Opportunity:**
Comprehensive environmental optimization yields {optimization_roi:.0f}% ROI within {payback_months:.0f} months, fundamentally transforming hidden costs into visible savings and measurable value.

**Business Case Revolution:**
This analysis revolutionizes investment priorities - comfort and air quality improvements become profitable investments with quantifiable returns, not discretionary amenities.""",
                evidence_patterns=[
                    "Total hidden costs: ${hidden_total:.0f} AUD representing {invisible_percentage:.0f}% of visible energy costs",
                    "Productivity impact quantification: {comfort_impact_days:.0f} days × {affected_occupants:.0f} people × ${daily_productivity_loss:.0f} daily loss",
                    "ROI potential: {optimization_roi:.0f}% return on comprehensive environmental optimization investment",
                    "Payback period: {payback_months:.0f} months to full cost recovery through hidden cost elimination"
                ],
                business_impact_template="Hidden cost recovery potential: ${hidden_total:.0f} AUD annual invisible costs + {optimization_roi:.0f}% optimization ROI = ${total_value_opportunity:.0f} AUD total value opportunity",
                surprise_level="very_high",
                variables={
                    "hidden_total": (18000, 55000),
                    "comfort_productivity_cost": (8500, 22000),
                    "air_quality_cognitive_cost": (5500, 18000),
                    "equipment_inefficiency_cost": (3500, 12000),
                    "complaint_handling_cost": (500, 3000),
                    "comfort_impact_days": (45, 95),
                    "affected_occupants": (25, 85),
                    "daily_productivity_loss": (15, 45),
                    "poor_air_hours": (180, 420),
                    "cognitive_hourly_cost": (25, 55),
                    "premature_wear_cost": (2000, 7000),
                    "control_waste_cost": (1200, 4500),
                    "reactive_premium": (300, 1500),
                    "complaint_hours": (25, 120),
                    "hourly_labor_cost": (45, 85),
                    "invisible_percentage": (45, 85),
                    "optimization_roi": (140, 280),
                    "payback_months": (8, 18),
                    "total_value_opportunity": (43000, 142000)
                }
            )
        ])
        
        return templates
    
    def _load_australian_context(self) -> Dict[str, Any]:
        """加载澳洲特定背景信息"""
        return {
            "climate_zones": {
                "tropical": ["Darwin", "Cairns", "Townsville"],
                "subtropical": ["Brisbane", "Gold Coast"],
                "temperate": ["Sydney", "Adelaide", "Perth"],
                "cool_temperate": ["Melbourne", "Hobart"]
            },
            "building_standards": {
                "ncc_sections": ["Section J Energy Efficiency", "Section F Health and Amenity"],
                "nabers_ratings": [1, 2, 3, 4, 5, 6],
                "green_star_categories": ["Indoor Environment Quality", "Energy", "Management"]
            },
            "business_context": {
                "work_culture": ["collaborative consultation culture", "early adopter innovation focus", "results-driven performance orientation"],
                "seasonal_patterns": ["December-February peak cooling", "June-August minimal heating", "shoulder season natural ventilation"],
                "economic_factors": ["high energy costs", "productivity focus", "sustainability emphasis"]
            },
            "regulatory_environment": {
                "workplace_safety": "Safe Work Australia guidelines",
                "building_codes": "Building Code of Australia (BCA)",
                "energy_efficiency": "Minimum Energy Performance Standards (MEPS)"
            }
        }
    
    def _load_business_multipliers(self) -> Dict[str, float]:
        """加载澳洲商业成本乘数"""
        return {
            "electricity_cost_per_kwh": 0.25,  # AUD per kWh average commercial rate
            "labor_cost_per_hour": 65,  # AUD average facility management hourly rate
            "productivity_value_per_person_day": 180,  # AUD daily productivity value
            "maintenance_callout_base_cost": 250,  # AUD base maintenance call cost
            "hvac_equipment_replacement_multiplier": 1.2,  # Australian installation cost factor
            "energy_escalation_rate": 0.06,  # Annual energy cost increase rate
            "carbon_cost_per_tonne": 45  # AUD carbon pricing impact
        }
    
    def generate_insight_training_data(
        self, 
        num_samples: int = 2000, 
        output_file: str = "datasets/insight_training_data.jsonl"
    ) -> Dict[str, Any]:
        """生成洞察导向训练数据"""
        
        training_samples = []
        generation_stats = {
            "total_samples": num_samples,
            "by_pattern_type": {},
            "by_surprise_level": {},
            "australian_context_samples": 0,
            "business_focus_samples": 0
        }
        
        # 模式类型权重分配
        pattern_weights = {
            "temporal_paradox": 0.25,
            "temporal_pattern": 0.15,
            "surprising_correlation": 0.20,
            "predictive_correlation": 0.15,
            "behavioral_inference": 0.15,
            "equipment_story": 0.10
        }
        
        for i in range(num_samples):
            # 根据权重选择模式类型
            pattern_type = self._weighted_choice(pattern_weights)
            
            # 选择对应的模板
            applicable_templates = [t for t in self.insight_templates if t.pattern_type == pattern_type]
            if not applicable_templates:
                continue
                
            template = random.choice(applicable_templates)
            
            # 生成样本
            sample = self._generate_sample_from_template(template)
            
            if sample:
                training_samples.append(sample)
                
                # 更新统计
                self._update_generation_stats(generation_stats, template, sample)
        
        # 保存训练数据
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            for sample in training_samples:
                f.write(json.dumps(sample, ensure_ascii=False) + '\n')
        
        generation_stats["samples_generated"] = len(training_samples)
        generation_stats["output_file"] = str(output_path)
        
        print(f"✓ Generated {len(training_samples)} insight training samples")
        print(f"✓ Saved to: {output_path}")
        
        return generation_stats
    
    def _weighted_choice(self, weights: Dict[str, float]) -> str:
        """根据权重随机选择"""
        choices = list(weights.keys())
        weights_list = list(weights.values())
        return random.choices(choices, weights=weights_list)[0]
    
    def _generate_sample_from_template(self, template: InsightTemplate) -> Optional[Dict[str, Any]]:
        """从模板生成单个训练样本"""
        try:
            # 生成变量值
            variables = {}
            for var_name, (min_val, max_val) in template.variables.items():
                if isinstance(min_val, str):
                    # 处理字符串选择
                    variables[var_name] = random.choice([min_val, max_val])
                else:
                    # 处理数值范围
                    variables[var_name] = random.uniform(min_val, max_val)
            
            # 生成数据上下文
            data_context = self._generate_realistic_data_context(template.pattern_type, variables)
            
            # 填充模板
            title = template.title_template.format(**variables)
            insight_text = template.insight_template.format(**variables)
            
            # 生成证据列表
            evidence = []
            for evidence_pattern in template.evidence_patterns:
                evidence.append(evidence_pattern.format(**variables))
            
            # 生成商业影响
            business_impact = template.business_impact_template.format(**variables)
            
            # 添加澳洲特定背景
            if template.australian_context:
                insight_text = self._add_australian_context(insight_text, template.pattern_type)
            
            # 构建训练样本
            training_sample = {
                "instruction": "You are a senior building performance analyst specializing in Australian commercial buildings. Analyze the provided IAQ data and generate surprising, actionable insights that reveal hidden patterns and business opportunities. Focus on counterintuitive findings that provide 'aha moments' while maintaining professional credibility.",
                "input": f"""Building Context: {json.dumps(data_context['building_context'], indent=2)}

Data Analysis Request: Analyze the environmental data patterns and provide deep insights that reveal hidden relationships, unexpected correlations, or counterintuitive findings that could surprise building managers while remaining credible and actionable.

Sensor Data: {json.dumps(data_context['sensor_data'], indent=2)}

Historical Context: {json.dumps(data_context['historical_context'], indent=2)}

Focus Areas: Look for temporal paradoxes, behavioral correlations, equipment personality patterns, hidden costs, and surprising productivity relationships.""",
                "output": f"""# {title}

{insight_text}

**Supporting Evidence:**
{chr(10).join(f"- {e}" for e in evidence)}

**Business Impact:**
{business_impact}

**Confidence Level:** {self._calculate_confidence_level(template.surprise_level)}

**Implementation Priority:** {self._determine_implementation_priority(variables)}

**Australian Context Considerations:**
{self._generate_australian_considerations(template.pattern_type)}"""
            }
            
            return training_sample
            
        except Exception as e:
            print(f"Error generating sample from template {template.pattern_type}: {e}")
            return None
    
    def _generate_realistic_data_context(self, pattern_type: str, variables: Dict[str, Any]) -> Dict[str, Any]:
        """生成真实的数据上下文"""
        
        # 建筑上下文
        building_types = ["office tower", "corporate campus", "mixed-use complex", "educational facility"]
        locations = random.choice(list(self.australian_context["climate_zones"].values()))
        
        building_context = {
            "building_type": random.choice(building_types),
            "location": random.choice(locations),
            "floor_area": f"{random.randint(5000, 85000)} m²",
            "occupancy": f"{random.randint(150, 3500)} people",
            "hvac_system": random.choice(["VAV with central plant", "VRF system", "Hybrid system", "All-air system"]),
            "age": f"{random.randint(2, 25)} years",
            "nabers_rating": f"{random.randint(3, 6)} stars"
        }
        
        # 传感器数据（根据模式类型生成）
        sensor_data = self._generate_pattern_specific_data(pattern_type, variables)
        
        # 历史上下文
        historical_context = {
            "monitoring_period": f"{random.randint(6, 24)} months",
            "previous_issues": random.choice([
                "Intermittent comfort complaints",
                "Energy consumption above benchmark",
                "Equipment maintenance frequency above average",
                "Occupant satisfaction below target"
            ]),
            "recent_changes": random.choice([
                "New HVAC control system installation",
                "Office layout reconfiguration",
                "Occupancy pattern changes due to hybrid work",
                "Building management system upgrade"
            ])
        }
        
        return {
            "building_context": building_context,
            "sensor_data": sensor_data,
            "historical_context": historical_context
        }
    
    def _generate_pattern_specific_data(self, pattern_type: str, variables: Dict[str, Any]) -> Dict[str, Any]:
        """根据模式类型生成特定的传感器数据"""
        
        base_data = {
            "timestamps": [f"2024-01-{day:02d}T{hour:02d}:00" 
                          for day in range(1, 8) for hour in range(8, 18)],
            "room_id": f"Level_{random.randint(5, 25)}_Zone_{random.choice(['A', 'B', 'C', 'D'])}"
        }
        
        if pattern_type in ["temporal_paradox", "temporal_pattern"]:
            # 生成体现时间模式的数据
            base_data.update({
                "temperature": [20 + 3 * math.sin(i * 0.3) + random.gauss(0, 0.5) for i in range(70)],
                "co2": [400 + 200 * (1 + math.sin(i * 0.2)) + random.gauss(0, 20) for i in range(70)],
                "humidity": [45 + 10 * math.sin(i * 0.1) + random.gauss(0, 2) for i in range(70)],
                "occupancy": [max(0, 20 + 15 * math.sin(i * 0.4) + random.gauss(0, 3)) for i in range(70)]
            })
            
        elif pattern_type in ["surprising_correlation", "predictive_correlation"]:
            # 生成体现相关性的数据
            base_data.update({
                "temperature": [22 + random.gauss(0, 1.5) for _ in range(70)],
                "co2": [450 + random.gauss(0, 150) for _ in range(70)],
                "humidity": [50 + random.gauss(0, 10) for _ in range(70)],
                "outdoor_conditions": {
                    "weather": random.choice(["sunny", "cloudy", "overcast", "rainy"]),
                    "temperature": f"{random.randint(15, 35)}°C",
                    "humidity": f"{random.randint(40, 80)}%"
                }
            })
            
        elif pattern_type == "behavioral_inference":
            # 生成体现行为模式的数据
            base_data.update({
                "co2_morning_rate": [400 + i * 15 + random.gauss(0, 10) for i in range(25)],
                "co2_afternoon_rate": [800 - i * 5 + random.gauss(0, 15) for i in range(25)],
                "movement_patterns": [random.randint(5, 50) for _ in range(70)],
                "meeting_room_usage": [random.randint(0, 8) for _ in range(70)]
            })
            
        elif pattern_type == "equipment_story":
            # 生成体现设备性能的数据
            base_data.update({
                "system_response_times": [8 + i * 0.5 + random.gauss(0, 1) for i in range(24)],
                "efficiency_metrics": [95 - i * 1.2 + random.gauss(0, 2) for i in range(24)],
                "energy_consumption": [100 + i * 5 + random.gauss(0, 8) for i in range(24)],
                "compressor_cycles": [random.randint(8, 25) for _ in range(24)]
            })
            
        return base_data
    
    def _add_australian_context(self, insight_text: str, pattern_type: str) -> str:
        """添加澳洲特定背景信息"""
        australian_additions = [
            "\n\n**Australian Climate Considerations:**\nThis pattern is particularly relevant in Australian commercial buildings due to extreme temperature variations and high cooling loads during summer months (December-February).",
            
            "\n\n**NABERS Rating Impact:**\nImplementing this optimization could improve the building's NABERS energy rating by 0.5-1.0 stars, significantly enhancing property value and tenant attraction.",
            
            "\n\n**NCC Compliance Note:**\nThis finding aligns with National Construction Code Section J requirements while revealing opportunities to exceed minimum standards through intelligent operation.",
            
            "\n\n**Regional Adaptation:**\nThe pattern intensity varies across Australian climate zones - stronger effects observed in Brisbane/Sydney (subtropical/temperate) compared to Melbourne/Adelaide (cool temperate)."
        ]
        
        return insight_text + random.choice(australian_additions)
    
    def _calculate_confidence_level(self, surprise_level: str) -> str:
        """基于惊喜程度计算置信度"""
        confidence_mapping = {
            "very_high": "High (85-92%) - Strong statistical correlation with substantial supporting evidence",
            "high": "High (78-87%) - Clear pattern with good supporting data and precedent cases", 
            "medium_high": "Moderate-High (72-85%) - Consistent pattern with some variability but clear trend",
            "medium": "Moderate (65-78%) - Observable pattern with reasonable supporting evidence",
            "low": "Moderate (60-70%) - Emerging pattern requiring additional validation"
        }
        return confidence_mapping.get(surprise_level, "Moderate (70%)")
    
    def _determine_implementation_priority(self, variables: Dict[str, Any]) -> str:
        """确定实施优先级"""
        # 基于业务影响计算优先级
        total_impact = 0
        impact_keys = ['annual_cost', 'total_impact', 'annual_savings_potential', 'hidden_total']
        
        for key in impact_keys:
            if key in variables:
                total_impact += variables[key]
        
        if total_impact > 25000:
            return "High - Significant business impact justifies immediate implementation"
        elif total_impact > 10000:
            return "Medium-High - Strong ROI case supports implementation within 3-6 months"
        else:
            return "Medium - Consider implementation as part of next maintenance cycle"
    
    def _generate_australian_considerations(self, pattern_type: str) -> str:
        """生成澳洲特定考虑因素"""
        considerations = {
            "temporal_paradox": "Consider Australian work culture patterns including extended lunch breaks and flexible work arrangements that may amplify temporal effects.",
            "surprising_correlation": "Weather variability across Australian climate zones (tropical to cool temperate) creates diverse correlation strengths requiring regional calibration.",
            "predictive_correlation": "Australian building codes and maintenance standards provide framework for implementing predictive strategies with regulatory compliance.",
            "behavioral_inference": "Australian workplace consultation culture and collaborative decision-making patterns create distinct environmental signatures.",
            "equipment_story": "High Australian energy costs make equipment optimization particularly valuable, with potential for significant operational savings.",
            "economic_revelation": "Strong Australian focus on sustainability and energy efficiency creates business case support for comprehensive environmental optimization."
        }
        
        return considerations.get(pattern_type, "Consider local Australian building standards and climate conditions when implementing recommendations.")
    
    def _update_generation_stats(self, stats: Dict[str, Any], template: InsightTemplate, sample: Dict[str, Any]):
        """更新生成统计信息"""
        # 按模式类型
        if template.pattern_type not in stats["by_pattern_type"]:
            stats["by_pattern_type"][template.pattern_type] = 0
        stats["by_pattern_type"][template.pattern_type] += 1
        
        # 按惊喜程度
        if template.surprise_level not in stats["by_surprise_level"]:
            stats["by_surprise_level"][template.surprise_level] = 0
        stats["by_surprise_level"][template.surprise_level] += 1
        
        # 澳洲背景样本
        if template.australian_context:
            stats["australian_context_samples"] += 1
        
        # 商业焦点样本
        if "business" in sample["output"].lower() or "cost" in sample["output"].lower():
            stats["business_focus_samples"] += 1

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Generate insight-oriented training data for IAQ analysis")
    parser.add_argument("--samples", type=int, default=2000, help="Number of training samples to generate")
    parser.add_argument("--output", type=str, default="datasets/insight_training_data.jsonl", help="Output file path")
    parser.add_argument("--australian-focus", action="store_true", help="Focus on Australian building context")
    parser.add_argument("--surprise-level", choices=["conservative", "balanced", "bold"], default="balanced", help="Overall surprise level for insights")
    
    args = parser.parse_args()
    
    print("🧠 Generating Insight-Oriented Training Data...")
    print(f"📊 Samples: {args.samples}")
    print(f"🇦🇺 Australian Focus: {args.australian_focus}")
    print(f"🎯 Surprise Level: {args.surprise_level}")
    
    # 创建生成器
    generator = AustralianIAQInsightGenerator(australian_focus=args.australian_focus)
    
    # 生成训练数据
    stats = generator.generate_insight_training_data(
        num_samples=args.samples,
        output_file=args.output
    )
    
    # 输出统计信息
    print("\n📈 Generation Statistics:")
    print(f"✓ Total samples generated: {stats['samples_generated']}")
    print(f"✓ Australian context samples: {stats['australian_context_samples']}")
    print(f"✓ Business focus samples: {stats['business_focus_samples']}")
    
    print("\n📊 By Pattern Type:")
    for pattern_type, count in stats["by_pattern_type"].items():
        percentage = (count / stats['samples_generated']) * 100
        print(f"  {pattern_type}: {count} ({percentage:.1f}%)")
    
    print("\n🎯 By Surprise Level:")
    for surprise_level, count in stats["by_surprise_level"].items():
        percentage = (count / stats['samples_generated']) * 100
        print(f"  {surprise_level}: {count} ({percentage:.1f}%)")
    
    print(f"\n✅ Training data saved to: {stats['output_file']}")
    print("🚀 Ready for QLoRA fine-tuning!")

if __name__ == "__main__":
    main()