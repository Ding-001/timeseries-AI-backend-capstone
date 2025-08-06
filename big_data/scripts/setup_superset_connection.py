#!/usr/bin/env python3
"""
配置Superset连接Hive数据源
需要在Superset容器中运行或通过API调用
"""
import requests
import json
import time

def setup_hive_connection():
    """设置Hive连接"""
    
    # Superset配置
    superset_url = "http://localhost:8088"
    admin_username = "admin"
    admin_password = "admin"
    
    # 登录获取token
    login_data = {
        "username": admin_username,
        "password": admin_password,
        "provider": "db"
    }
    
    session = requests.Session()
    
    try:
        # 登录
        login_response = session.post(f"{superset_url}/api/v1/security/login", json=login_data)
        if login_response.status_code != 200:
            print(f"登录失败: {login_response.text}")
            return False
        
        # 获取CSRF token
        csrf_response = session.get(f"{superset_url}/api/v1/security/csrf_token")
        csrf_token = csrf_response.json().get('result')
        
        # 设置header
        headers = {
            'X-CSRFToken': csrf_token,
            'Content-Type': 'application/json'
        }
        
        # Hive连接配置
        hive_config = {
            "database_name": "Hive IAQ Archive",
            "sqlalchemy_uri": "hive://hive@hive-server:10000/iaq_archive",
            "cache_timeout": 3600,
            "expose_in_sqllab": True,
            "allow_run_async": True,
            "allow_ctas": True,
            "allow_cvas": True,
            "allow_dml": False,
            "configuration_method": "sqlalchemy_form",
            "driver": "hive",
            "extra": json.dumps({
                "metadata_params": {},
                "engine_params": {
                    "connect_args": {
                        "auth": "NONE"
                    }
                }
            })
        }
        
        # 创建数据库连接
        db_response = session.post(
            f"{superset_url}/api/v1/database/", 
            json=hive_config,
            headers=headers
        )
        
        if db_response.status_code == 201:
            print("Hive数据源添加成功!")
            db_id = db_response.json().get('id')
            
            # 测试连接
            test_response = session.post(
                f"{superset_url}/api/v1/database/{db_id}/test_connection",
                headers=headers
            )
            
            if test_response.status_code == 200:
                print("Hive连接测试成功!")
            else:
                print(f"Hive连接测试失败: {test_response.text}")
            
            return True
        else:
            print(f"添加Hive数据源失败: {db_response.text}")
            return False
            
    except Exception as e:
        print(f"配置过程中出错: {e}")
        return False

def create_sample_dataset():
    """创建示例数据集"""
    print("创建示例数据集...")
    
    # 这里可以添加创建Dataset和Chart的代码
    # 由于Superset API较复杂，建议手动在UI中创建
    
    sample_queries = [
        """
        -- 每日IAQ数据趋势
        SELECT 
            DATE(timeslot) as date,
            space_identifier,
            AVG(CASE WHEN metric = 'temperature' THEN value END) as avg_temp,
            AVG(CASE WHEN metric = 'humidity' THEN value END) as avg_humidity,
            AVG(CASE WHEN metric = 'co2' THEN value END) as avg_co2
        FROM iaq_archive.iaq_fact_archive
        WHERE year = 2024 AND month = 12
        GROUP BY DATE(timeslot), space_identifier
        ORDER BY date DESC;
        """,
        
        """
        -- 房间环境质量对比
        SELECT 
            space_identifier,
            year, month,
            AVG(temperature) as avg_temperature,
            AVG(humidity) as avg_humidity,
            AVG(co2) as avg_co2,
            COUNT(*) as record_count
        FROM iaq_archive.iaq_wide_archive
        WHERE year = 2024 AND month = 12
        GROUP BY space_identifier, year, month
        ORDER BY avg_co2 DESC;
        """,
        
        """
        -- 历史数据月度统计
        SELECT 
            year, month,
            COUNT(DISTINCT space_identifier) as room_count,
            COUNT(*) as total_records,
            MIN(timeslot) as earliest_record,
            MAX(timeslot) as latest_record
        FROM iaq_archive.iaq_fact_archive
        GROUP BY year, month
        ORDER BY year DESC, month DESC;
        """
    ]
    
    print("示例查询语句:")
    for i, query in enumerate(sample_queries, 1):
        print(f"\n=== 查询 {i} ===")
        print(query.strip())

if __name__ == '__main__':
    print("配置Superset连接Hive...")
    
    # 等待Superset启动
    print("等待Superset服务启动...")
    time.sleep(10)
    
    if setup_hive_connection():
        create_sample_dataset()
        print("\n配置完成! 请访问 http://localhost:8088 查看Superset")
        print("用户名: admin")
        print("密码: admin")
        print("\n在SQL Lab中可以使用上述示例查询测试Hive连接")
    else:
        print("配置失败，请检查Superset服务状态")