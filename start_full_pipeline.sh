#!/bin/bash

echo "🚀 Starting Full IAQ Data Pipeline..."
echo "====================================="

# Create network (if not exists)
docker network create traefik-public 2>/dev/null || true

echo "📦 Building and starting core services..."
docker-compose up -d --build db kafka zookeeper backend

echo "⏳ Waiting for services to be healthy..."
sleep 30

echo "🔍 Checking service health..."
docker-compose ps

echo ""
echo "🎯 Starting full pipeline with sensor simulator and consumer..."
docker-compose --profile full up -d --build

echo ""
echo "📊 Pipeline Status:"
echo "==================="
docker-compose ps

echo ""
echo "🎉 Full IAQ Data Pipeline is now running!"
echo ""
echo "📋 Services available:"
echo "  • Backend API: http://localhost:8000"
echo "  • Kafka UI: http://localhost:8081"
echo "  • Adminer (DB): http://localhost:8080"
echo "  • Mailcatcher: http://localhost:1080"
echo ""
echo "📈 Data Flow:"
echo "  Sensor Simulator → Kafka → Consumer → PostgreSQL"
echo ""
echo "⚙️  To stop all services:"
echo "  docker-compose --profile full down"
echo ""
echo "📝 To view logs:"
echo "  docker-compose logs -f sensor-simulator"
echo "  docker-compose logs -f iaq-consumer"