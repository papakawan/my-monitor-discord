import os
import time
import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime

def get_driver():
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--ignore-certificate-errors')
    options.add_argument("--window-size=1920,1080")
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def send_to_discord(webhook_url, title, file_path):
    if not webhook_url: return
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = {"content": f"🗄️ **HPE 3PAR Storage Report**\n📌 **{title}**\n⏰ {timestamp}"}
    try:
        with open(file_path, "rb") as f:
            requests.post(webhook_url, data=payload, files={"file": f})
            print(f"✅ Sent {title} to Discord")
    except Exception as e: print(f"!! Discord Error: {e}")

def run_3par_monitor():
    ip = os.getenv("HPE_3PAR_IP")
    user = os.getenv("HPE_3PAR_USER")
    pw = os.getenv("HPE_3PAR_PASS")
    webhook_url = os.getenv("HPE_3PAR_WEBHOOK_URL")

    print(f"\n🚀 [3PAR] Target: {ip}")
    driver = get_driver()
    
    try:
        # 1. Login
        driver.get(f"https://{ip}:8443/#/login")
        time.sleep(5)
        driver.find_element(By.ID, "hp-login-user").send_keys(user)
        p_field = driver.find_element(By.NAME, "password")
        p_field.send_keys(pw)
        p_field.send_keys(Keys.ENTER)
        
        # 2. รอ Tutorial โผล่มา (15-20 วิ)
        print("Waiting for Tutorial elements to load...")
        time.sleep(20)

        # --- ท่าไม้ตาย: สั่งทำลายและคลิกผ่าน ID ที่เห็นในรูปเป๊ะๆ ---
        print("Executing cleanup script based on Inspect Element...")
        driver.execute_script("""
            // 1. ลองกดปุ่ม Close (ตาม ID ในรูปที่ 2)
            var closeBtn = document.getElementById('hp-tutorial-close');
            if (closeBtn) { closeBtn.click(); }
            
            // 2. ลบทิ้งทั้ง Container และ Overlay (ตาม ID ในรูปที่ 1)
            var idsToRemove = [
                'hp-tutorial-container', 
                'hp-tutorial-overlay', 
                'hp-tutorial-step', 
                'hp-tutorial-focus'
            ];
            idsToRemove.forEach(function(id) {
                var el = document.getElementById(id);
                if (el) { el.remove(); }
            });

            // 3. ลบ Canvas ทิ้งด้วย (เห็นในรูปที่ 1 ใต้ Overlay)
            var canvases = document.querySelectorAll('canvas');
            canvases.forEach(function(c) { 
                if (c.width < 1000) { c.remove(); } // ลบเฉพาะ canvas ของ tutorial
            });

            // 4. แก้ไข CSS ของ Body เพื่อให้กลับมาคลิก/เลื่อนได้ปกติ
            document.body.style.overflow = 'auto';
            document.body.style.pointerEvents = 'auto';
        """)
        
        time.sleep(5) # รอนิ่งๆ ให้หน้าจอหายเบลอ

        # 3. แคป Dashboard
        dash_file = "3par_dashboard.png"
        driver.save_screenshot(dash_file)
        send_to_discord(webhook_url, "System Dashboard (Clean)", dash_file)

        # 4. ไปหน้า Activity
        print("Switching to Activity page...")
        driver.get(f"https://{ip}:8443/#/activity")
        time.sleep(15)
        # สั่งลบอีกรอบกันเหนียว
        driver.execute_script("document.querySelectorAll('[id*=\"tutorial\"], canvas').forEach(el => el.remove());")
        
        act_file = "3par_activity.png"
        driver.save_screenshot(act_file)
        send_to_discord(webhook_url, "System Activity", act_file)

        print("✨ [3PAR] All steps completed!")

    except Exception as e:
        print(f"❌ 3PAR Error: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    run_3par_monitor()
