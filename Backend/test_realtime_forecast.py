import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.api.routes.realtime_forecast import get_hourly_forecast, get_anomaly_summary

client = TestClient(app)

class TestRealtimeForecast:
    
    @patch('app.api.routes.realtime_forecast.get_db_connection')
    def test_hourly_forecast_endpoint(self, mock_db):
        """测试小时预测接口"""
        # 模拟数据库返回结果
        mock_cursor = Mock()
        mock_conn = Mock()
        mock_conn.cursor.return_value = mock_cursor
        mock_db.return_value = mock_conn
        
        # 模拟查询结果
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        future_time = now + timedelta(hours=1)
        
        mock_cursor.fetchall.return_value = [
            (future_time, 'ROOM_001', 'L1', 'BUILD_A', 800.5, 22.3, 45.2, 2.1),
            (future_time, 'ROOM_002', 'L1', 'BUILD_A', 750.2, 21.8, 42.8, 1.8),
            (future_time, 'ROOM_003', 'L2', 'BUILD_A', 820.7, 23.1, 48.5, 3.2),
        ]
        
        # 发送请求
        response = client.get("/realtime-forecast/hourly?hours_ahead=1")
        
        # 验证响应
        assert response.status_code == 200
        data = response.json()
        
        assert "total_floors" in data
        assert "forecast_time" in data
        assert "floors" in data
        assert data["total_floors"] >= 1
        
        # 验证楼层数据结构
        for floor in data["floors"]:
            assert "floor_id" in floor
            assert "room_count" in floor
            assert "rooms" in floor
            
            # 验证房间数据结构
            for room in floor["rooms"]:
                assert "room_id" in room
                assert "forecasts" in room
                assert "anomalies" in room
                
                # 验证预测数据结构
                for forecast in room["forecasts"]:
                    assert "room_id" in forecast
                    assert "timestamp" in forecast
                    # 至少有一个指标值
                    has_data = any([
                        forecast.get("co2") is not None,
                        forecast.get("temperature") is not None,
                        forecast.get("humidity") is not None,
                        forecast.get("occupancy") is not None
                    ])
                    assert has_data, "预测数据应该至少包含一个指标值"

    @patch('app.api.routes.realtime_forecast.get_db_connection')
    def test_anomaly_summary_endpoint(self, mock_db):
        """测试异常汇总接口"""
        # 模拟数据库连接和查询结果
        mock_cursor = Mock()
        mock_conn = Mock()
        mock_conn.cursor.return_value = mock_cursor
        mock_db.return_value = mock_conn
        
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        future_time = now + timedelta(hours=1)
        
        # 模拟包含异常值的数据
        mock_cursor.fetchall.return_value = [
            (future_time, 'ROOM_001', 'L1', 'BUILD_A', 2500.0, 22.3, 45.2, 2.1),  # CO2异常高
            (future_time, 'ROOM_002', 'L1', 'BUILD_A', 750.2, 40.0, 42.8, 1.8),   # 温度异常高
            (future_time, 'ROOM_003', 'L2', 'BUILD_A', 820.7, 23.1, 10.0, 3.2),   # 湿度异常低
        ]
        
        # 发送请求
        response = client.get("/realtime-forecast/anomalies/summary?hours_ahead=1")
        
        # 验证响应
        assert response.status_code == 200
        data = response.json()
        
        assert "summary" in data
        assert "breakdown" in data
        assert "forecast_time" in data
        
        # 验证汇总信息
        summary = data["summary"]
        assert "total_rooms" in summary
        assert "total_floors" in summary
        assert "total_anomalies" in summary
        assert "anomaly_rate" in summary
        
        # 验证分类统计
        breakdown = data["breakdown"]
        assert "by_type" in breakdown
        assert "by_severity" in breakdown
        assert "by_parameter" in breakdown

    def test_invalid_hours_ahead_parameter(self):
        """测试无效的hours_ahead参数"""
        # 测试超出范围的参数
        response = client.get("/realtime-forecast/hourly?hours_ahead=25")
        assert response.status_code == 422  # 参数验证错误
        
        response = client.get("/realtime-forecast/hourly?hours_ahead=0")
        assert response.status_code == 422  # 参数验证错误

    @patch('app.api.routes.realtime_forecast.get_db_connection')
    def test_no_data_found(self, mock_db):
        """测试无数据情况"""
        mock_cursor = Mock()
        mock_conn = Mock()
        mock_conn.cursor.return_value = mock_cursor
        mock_db.return_value = mock_conn
        
        # 模拟空结果
        mock_cursor.fetchall.return_value = []
        
        response = client.get("/realtime-forecast/hourly?hours_ahead=1")
        assert response.status_code == 404

    @patch('app.api.routes.realtime_forecast.get_db_connection')
    def test_database_connection_error(self, mock_db):
        """测试数据库连接错误"""
        mock_db.side_effect = Exception("Database connection failed")
        
        response = client.get("/realtime-forecast/hourly?hours_ahead=1")
        assert response.status_code == 500

if __name__ == "__main__":
    pytest.main([__file__, "-v"])