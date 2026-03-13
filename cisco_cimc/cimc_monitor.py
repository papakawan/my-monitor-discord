import os
import time
import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime
from dotenv import load_dotenv

# 1. โหลดค่าจาก .env (ย้อนกลับไป 1 step เพราะไฟล์นี้อยู่ใน folder ย่อย)
env_path = os.path.join(os.path.dirname(__file__), '../.env')
load_dotenv(env_path)

def get_driver():
    options = Options()
    options.add_argument('--headless=new')  # รันแบบไม่เปิดหน้าจอ (สำหรับ Docker)
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--ignore-certificate-errors') # ข้ามหน้าแจ้งเตือน SSL หมดอายุ
    options.add_argument("--window-size=1920,1080")
    
    # ใช้ WebDriverManager จัดการ Driver ให้อัตโนมัติ
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def send_to_discord(webhook_url, ip, file_path):
    if not webhook_url:
        print(f"❌ Error: Webhook URL not found in .env")
        return
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = {
        "content": f"🚀 **Cisco CIMC Status Report**\n🖥️ **Server IP:** `{ip}`\n⏰ **Time:** {timestamp}"
    }
    
    try:
        with open(file_path, "rb") as f:
            response = requests.post(webhook_url, data=payload, files={"file": f})
            if response.status_code == 204 or response.status_code == 200:
                print(f"✅ Sent report for {ip} to Discord")
            else:
                print(f"❌ Failed to send Discord. Status: {response.status_code}")
    except Exception as e:
        print(f"!! Discord Error for {ip}: {e}")

def run_monitor(ip, user, pw, webhook_url):
    print(f"\n🔍 [Cisco] Starting monitor for: {ip}")
    driver = get_driver()
    wait = WebDriverWait(driver, 30)

    try:
        # --- ด่านที่ 1: เข้าหน้าเว็บ ---
        driver.get(f"https://{ip}")
        time.sleep(5)

        # --- ด่านที่ 2: Bypass Privacy Screen (หน้าจอแดง/ขาว) ---
        if "Your connection isn't private" in driver.page_source or "Privacy error" in driver.title:
            try:
                driver.find_element(By.ID, "details-button").click()
                time.sleep(1)
                driver.find_element(By.ID, "proceed-link").click()
                print(f"   - Passed Privacy Security Screen")
            except:
                pass

        # --- ด่านที่ 3: Login ---
        print(f"   - Logging in...")
        u_field = wait.until(EC.presence_of_element_located((By.NAME, "username")))
        u_field.send_keys(user)
        
        p_field = driver.find_element(By.NAME, "password")
        p_field.send_keys(pw)
        p_field.send_keys(Keys.ENTER)

        # --- ด่านที่ 4: จัดการป๊อปอัพ Certificate Expired ---
        # รอให้หน้า Dashboard โหลดและป๊อปอัพเด้ง
        time.sleep(18) 
        
        print(f"   - Handling UI Popups...")
        driver.execute_script("""
            // 1. ลองคลิกปุ่ม OK บนแจ้งเตือน Certificate Expired
            var okBtn = document.querySelector('.dijitDialogPaneContent .xwtButton.primary') || 
                        document.querySelector('span[id*="ok"]') ||
                        document.querySelector('.dijitButtonNode');
            if (okBtn) { okBtn.click(); }
            
            // 2. สั่งลบ Dialog และ Overlay สีเทาๆ ออกให้หมดเพื่อให้เห็นกราฟ
            document.querySelectorAll('.dijitDialog, .dijitDialogUnderlay, .dijitDialogUnderlayWrapper').forEach(el => el.remove());
        """)
        
        time.sleep(3) # รอให้หน้าจอใส

        # --- ด่านที่ 5: แคปภาพหน้า Summary ---
        file_name = f"cisco_{ip.replace('.', '_')}.png"
        driver.save_screenshot(file_name)
        
        # ส่งรูป
        send_to_discord(webhook_url, ip, file_name)
        
        # ลบไฟล์ทิ้งหลังส่งเสร็จเพื่อประหยัดที่
        if os.path.exists(file_name):
            os.remove(file_name)

    except Exception as e:
        print(f"⚠️ Error monitoring {ip}: {str(e)[:100]}")
    finally:
        driver.quit()

def start():
    # ดึงค่าจาก .env ตามชื่อที่พี่ตั้งไว้
    user = os.getenv("CISCO_USER")
    pw = os.getenv("CISCO_PASS")
    webhook = os.getenv("CISCO_WEBHOOK_URL")
    # ดึงรายการ IPs มาทำเป็น List
    ips_str = os.getenv("CISCO_IPS", "")
    ips = [ip.strip() for ip in ips_str.split(",") if ip.strip()]

    if not ips:
        print("❌ No Cisco IPs found in .env")
        return

    for ip in ips:
        run_monitor(ip, user, pw, webhook)

if __name__ == "__main__":
    start()
