FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "pymodbus==3.6.9"
COPY plc_sim.py .
EXPOSE 502
CMD ["python", "-u", "plc_sim.py"]
