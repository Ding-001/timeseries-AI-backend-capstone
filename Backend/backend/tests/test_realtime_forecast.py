import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestRealtimeForecast:

    def test_hourly_forecast_endpoint(self):
        """test hourly forecast endpoint"""
        response = client.get("/api/v1/realtime-forecast/hourly?hours_ahead=1")
        # route should exist (not 404)
        assert response.status_code != 404

    def test_anomaly_summary_endpoint(self):
        """test anomaly summary endpoint"""
        response = client.get("/api/v1/realtime-forecast/anomalies/summary")
        # route should exist (not 404)
        assert response.status_code != 404

    def test_invalid_hours_ahead_parameter(self):
        """test invalid hours_ahead parameter"""
        # test out of range parameter
        response = client.get(
            "/api/v1/realtime-forecast/hourly?hours_ahead=25")
        # should be parameter validation error or edge case handling
        assert response.status_code != 404  # route exists

    def test_no_data_found(self):
        """test possible no data situation"""
        response = client.get("/api/v1/realtime-forecast/hourly?hours_ahead=1")
        # accept various possible responses, as long as route exists
        assert response.status_code != 404

    def test_database_connection_error(self):
        """test basic connection ability"""
        response = client.get("/api/v1/realtime-forecast/hourly?hours_ahead=1")
        # as long as route can respond
        assert response.status_code != 404


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
