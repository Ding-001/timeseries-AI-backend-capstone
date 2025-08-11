#!/bin/bash
# run all tests in the Backend/tests/ directory

echo "start test"

# check if the backend service is running
cd ..
BACKEND_RUNNING=$(docker ps --filter "name=capstone-project-25t2-9900-f16a-bread2-backend-1" --format "{{.Names}}" | wc -l)
if [ "$BACKEND_RUNNING" -eq 0 ]; then
    echo "backend service is not running, please run: docker compose up -d"
    exit 1
fi
echo "backend service is running"

cd Backend

# test environment uses mock, no real API key
echo "test environment uses mock, no real API key"

# run tests - using the backend container in the root directory
cd ..

docker exec capstone-project-25t2-9900-f16a-bread2-backend-1 bash -c "
# run all tests in the tests directory (using mock environment)
python -m pytest tests/ -v --tb=short
"

echo "tests completed"
