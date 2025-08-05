#!/usr/bin/env python3
"""
Superset Dashboard Setup Script
自动配置ETL数据源并创建IAQ监控Dashboard
"""

import requests
import json
import time
from datetime import datetime

# Superset配置
SUPERSET_URL = "http://localhost:8088"
USERNAME = "admin"
PASSWORD = "admin"

# ETL数据库配置 (从docker容器内部访问)
ETL_DB_CONFIG = {
    "database_name": "ETL Database",
    "sqlalchemy_uri": "postgresql://postgres:postgres@etl_db_1:5432/app",
    "expose_in_sqllab": True,
    "allow_run_async": True,
    "allow_dml": False,
}

class SupersetAPI:
    def __init__(self, base_url, username, password):
        self.base_url = base_url
        self.session = requests.Session()
        self.csrf_token = None
        self.login(username, password)
    
    def login(self, username, password):
        """登录Superset获取认证"""
        print("正在登录Superset...")
        
        # 获取登录页面和CSRF token
        login_page = self.session.get(f"{self.base_url}/login/")
        if login_page.status_code != 200:
            raise Exception(f"无法访问登录页面: {login_page.status_code}")
        
        # 提取CSRF token
        if 'csrf_token' in login_page.text:
            import re
            csrf_match = re.search(r'name="csrf_token" value="([^"]+)"', login_page.text)
            if csrf_match:
                self.csrf_token = csrf_match.group(1)
        
        # 登录
        login_data = {
            "username": username,
            "password": password,
            "csrf_token": self.csrf_token
        }
        
        login_response = self.session.post(
            f"{self.base_url}/login/",
            data=login_data,
            allow_redirects=False
        )
        
        if login_response.status_code not in [200, 302]:
            raise Exception(f"登录失败: {login_response.status_code}")
        
        print("✅ 登录成功")
    
    def create_database(self, config):
        """创建数据库连接"""
        print(f"正在创建数据库连接: {config['database_name']}")
        
        # 先检查是否已存在
        existing_db = self.session.get(f"{self.base_url}/api/v1/database/")
        if existing_db.status_code == 200:
            databases = existing_db.json().get('result', [])
            for db in databases:
                if db['database_name'] == config['database_name']:
                    print(f"✅ 数据库连接已存在: {config['database_name']}")
                    return db['id']
        
        # 创建新的数据库连接
        db_data = {
            "database_name": config['database_name'],
            "sqlalchemy_uri": config['sqlalchemy_uri'],
            "expose_in_sqllab": config.get('expose_in_sqllab', True),
            "allow_run_async": config.get('allow_run_async', True),
            "allow_dml": config.get('allow_dml', False),
        }
        
        response = self.session.post(
            f"{self.base_url}/api/v1/database/",
            json=db_data,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 201:
            db_id = response.json()['id']
            print(f"✅ 数据库连接创建成功: ID {db_id}")
            return db_id
        else:
            print(f"❌ 数据库连接创建失败: {response.status_code}")
            print(f"响应: {response.text}")
            return None
    
    def test_database_connection(self, db_id):
        """测试数据库连接"""
        print("正在测试数据库连接...")
        
        response = self.session.post(f"{self.base_url}/api/v1/database/{db_id}/test_connection")
        
        if response.status_code == 200:
            print("✅ 数据库连接测试成功")
            return True
        else:
            print(f"❌ 数据库连接测试失败: {response.status_code}")
            return False
    
    def create_dataset(self, db_id, table_name, schema="public"):
        """创建数据集"""
        print(f"正在创建数据集: {schema}.{table_name}")
        
        # 检查是否已存在
        existing_datasets = self.session.get(f"{self.base_url}/api/v1/dataset/")
        if existing_datasets.status_code == 200:
            datasets = existing_datasets.json().get('result', [])
            for dataset in datasets:
                if (dataset.get('table_name') == table_name and 
                    dataset.get('schema') == schema and 
                    dataset.get('database', {}).get('id') == db_id):
                    print(f"✅ 数据集已存在: {schema}.{table_name}")
                    return dataset['id']
        
        # 创建新数据集
        dataset_data = {
            "database": db_id,
            "schema": schema,
            "table_name": table_name
        }
        
        response = self.session.post(
            f"{self.base_url}/api/v1/dataset/",
            json=dataset_data,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 201:
            dataset_id = response.json()['id']
            print(f"✅ 数据集创建成功: ID {dataset_id}")
            return dataset_id
        else:
            print(f"❌ 数据集创建失败: {response.status_code}")
            print(f"响应: {response.text}")
            return None

def main():
    print("🚀 开始设置Superset Dashboard...")
    
    try:
        # 初始化API客户端
        api = SupersetAPI(SUPERSET_URL, USERNAME, PASSWORD)
        
        # 创建数据库连接
        db_id = api.create_database(ETL_DB_CONFIG)
        if not db_id:
            print("❌ 无法创建数据库连接，退出")
            return
        
        # 测试连接
        if not api.test_database_connection(db_id):
            print("❌ 数据库连接测试失败，退出")
            return
        
        # 创建数据集
        datasets = []
        
        # IAQ宽表数据集
        iaq_wide_id = api.create_dataset(db_id, "iaq_wide_v2")
        if iaq_wide_id:
            datasets.append(("IAQ Wide Table", iaq_wide_id))
        
        # IAQ窄表数据集  
        iaq_fact_id = api.create_dataset(db_id, "iaq_fact_v2")
        if iaq_fact_id:
            datasets.append(("IAQ Fact Table", iaq_fact_id))
        
        print(f"\n✅ 设置完成！")
        print(f"📊 数据库ID: {db_id}")
        print(f"📈 创建的数据集: {len(datasets)}个")
        for name, dataset_id in datasets:
            print(f"   - {name}: ID {dataset_id}")
        
        print(f"\n🌐 现在可以在Superset中创建图表了:")
        print(f"   访问: {SUPERSET_URL}")
        print(f"   用户名: {USERNAME}")
        print(f"   密码: {PASSWORD}")
        
        # 提供图表建议
        print(f"\n💡 推荐的图表类型:")
        print(f"   1. 时间序列图 - CO2/温度/湿度随时间变化")
        print(f"   2. 热力图 - 不同房间的环境指标对比")
        print(f"   3. 柱状图 - 房间占用率对比")
        print(f"   4. 散点图 - 温度与湿度相关性")
        print(f"   5. 时间表格 - 最新数据展示")
        
    except Exception as e:
        print(f"❌ 设置过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()