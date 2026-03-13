# ใช้ Python Slim
FROM python:3.10-slim

# ตั้งค่าพื้นฐาน
WORKDIR /app
ENV PYTHONUNBUFFERED=1

# แก้ไขส่วนการติดตั้ง Chrome (วิธีใหม่ที่ไม่มี apt-key)
RUN apt-get update && apt-get install -y \
    wget curl gnupg unzip \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://dl.google.com/linux/linux_signing_key.pub | gpg --dearmor -o /etc/apt/keyrings/google-chrome.gpg \
    && echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/google-chrome.gpg] http://dl.google.com/linux/chrome/deb/ stable main" > /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update && apt-get install -y google-chrome-stable \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# ติดตั้ง Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# คัดลอกโค้ดทั้งหมด
COPY . .

# รัน main.py
CMD ["python", "main.py"]
