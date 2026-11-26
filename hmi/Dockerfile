FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "pymodbus==3.6.9"
COPY hmi.py .
CMD ["python", "-u", "hmi.py"]
