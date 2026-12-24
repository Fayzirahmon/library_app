# 1. Start from an official image that already has Python
FROM python:3.12-slim
# 2. Work in this folder of the image
WORKDIR /app
# 3. Install the packages first (this layer is cached)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# 4. Copy the code and the data
COPY agent.py api.py rooms.csv ./
# 5. Document the port, then start the API
EXPOSE 8000
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]