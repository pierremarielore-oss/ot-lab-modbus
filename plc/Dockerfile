FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY plc_sim.py .

EXPOSE 502
CMD ["python", "-u", "plc_sim.py"]
