FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "pymodbus==3.6.9"
COPY attack.py .
CMD ["python", "-u", "attack.py"]
