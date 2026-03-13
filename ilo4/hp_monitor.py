import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
WEBHOOK_URL = os.getenv("HP_WEBHOOK_URL")

# รายชื่อเครื่อง (7 เครื่อง)
hp_devices = {
    "10.99.0.111": [os.getenv("ILO4_USER"), os.getenv("ILO4_PASS"), "DL380-hqec01-esxi"],
    "10.99.0.113": [os.getenv("ILO4_USER"), os.getenv("ILO4_PASS"), "DL380-hqec02-esxi"],
    "10.99.0.115": [os.getenv("ILO4_USER"), os.getenv("ILO4_PASS"), "DL380-hqec03-esxi"],
    "10.99.0.117": [os.getenv("ILO4_USER"), os.getenv("ILO4_PASS"), "DL380-hqec04-esxi"],
    "10.20.1.33":  [os.getenv("ILO4_USER"), os.getenv("ILO4_PASS"), "DL380-pqec01-esxi"],
    "10.20.1.35":  [os.getenv("ILO4_USER"), os.getenv("ILO4_PASS"), "DL380-pqec02-esxi"],
    "10.20.1.48":  [os.getenv("ILO4_USER"), os.getenv("ILO4_PASS"), "DL380-pqec03-esxi"],
}

def get_driver():
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--ignore-certificate-errors')
    options.add_argument('--allow-running-insecure-content')
    options.add_argument("--window-size=1920,1080")
    options.add_argument('--ssl-version-min=tls1.0') 
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def send_to_discord(ip, name, file_path, status, is_error=False):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    prefix = "⚠️ DEBUG" if is_error else "🟠 HP iLO 4 Report"
    content = (f"**{prefix}**\n🖥 **Server:** {name} ({ip})\n"
               f"📊 **Status:** {status}\n⏰ **Time:** {timestamp}")
    try:
        with open(file_path, "rb") as f:
            requests.post(WEBHOOK_URL, data={"content": content}, files={"file": f})
    except Exception as e:
        print(f"   !! Discord Error: {e}")

def run_monitor():
    print(f"\n🚀 [{datetime.now().strftime('%H:%M:%S')}] เริ่มตรวจสอบ iLO 4 ตามรอบเวลา...", flush=True)
    
    for ip, info in hp_devices.items():
        user, pw, name = info[0], info[1], info[2]
        driver = get_driver()
        wait = WebDriverWait(driver, 30)
        
        try:
            print(f">>> Checking: {name} ({ip})", flush=True)
            driver.get(f"https://{ip}")
            
            try:
                wait.until(EC.frame_to_be_available_and_switch_to_it((By.ID, "appFrame")))
            except: pass

            u_field = wait.until(EC.presence_of_element_located((By.ID, "usernameInput")))
            p_field = driver.find_element(By.ID, "passwordInput")
            
            driver.execute_script("arguments[0].value = arguments[1];", u_field, user)
            driver.execute_script("arguments[0].value = arguments[1];", p_field, pw)
            driver.execute_script("arguments[0].dispatchEvent(new Event('input', {bubbles:true}));", u_field)
            driver.execute_script("arguments[0].dispatchEvent(new Event('input', {bubbles:true}));", p_field)
            time.sleep(2)

            try:
                login_btn = driver.find_element(By.CSS_SELECTOR, '[data-cy="auth-loginButton"]')
                driver.execute_script("arguments[0].click();", login_btn)
            except:
                p_field.send_keys(Keys.ENTER)

            time.sleep(45) 
            driver.switch_to.default_content()
            save_path = f"{name}.png"
            driver.save_screenshot(save_path)
            send_to_discord(ip, name, save_path, "✅ Success")
            if os.path.exists(save_path): os.remove(save_path)

        except Exception as e:
            err_img = f"error_{name}.png"
            driver.save_screenshot(err_img)
            print(f"   ❌ Error at {name}: {str(e).splitlines()[0]}", flush=True)
            send_to_discord(ip, name, err_img, f"❌ Failed: {str(e).splitlines()[0]}", is_error=True)
            if os.path.exists(err_img): os.remove(err_img)
        finally:
            driver.quit()
            time.sleep(2)

if __name__ == "__main__":
    print("🚀 HP iLO 4 Monitor Started with Schedule (07:00, 12:00, 15:00)", flush=True)
    
    # รอบเวลาที่ต้องการตรวจสอบ
    target_hours = ["07:00", "12:00", "15:00"]
    last_run = ""

    while True:
        current_time = datetime.now().strftime("%H:%M")
        
        # ถ้าเวลาปัจจุบันตรงกับเป้าหมาย และยังไม่ได้รันในนาทีนี้
        if current_time in target_hours and current_time != last_run:
            run_monitor()
            last_run = current_time # บันทึกว่ารันรอบนี้ไปแล้ว
            print(f"\n😴 จบรอบ {current_time} พักรอรอบถัดไป...", flush=True)
        
        time.sleep(30) # เช็คทุกๆ 30 วินาที
