import os, time, requests, sys
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

def get_driver():
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--ignore-certificate-errors')
    options.add_argument('--allow-insecure-localhost')
    options.add_argument("--window-size=1920,1080")
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def send_to_discord(ip, name, file_path):
    webhook_url = os.getenv("APC_WEBHOOK_URL")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    content = f"🔋 **APC UPS Status Report**\n🖥 **Device:** {name} ({ip})\n⏰ **Time:** {timestamp}"
    try:
        if webhook_url:
            with open(file_path, "rb") as f:
                requests.post(webhook_url, data={"content": content}, files={"file": f})
    except Exception as e: print(f"!! Discord Error {name}: {e}")

def check_single_apc(ip, name):
    print(f">>> Checking APC: {name} ({ip})...", flush=True)
    driver = get_driver()
    wait = WebDriverWait(driver, 30)
    try:
        url = f"http://{ip}"
        driver.get(url)
        
        # Bypass SSL
        try:
            WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.ID, "details-button"))).click()
            driver.find_element(By.ID, "proceed-link").click()
        except: pass

        # Login
        u_field = wait.until(EC.visibility_of_element_located((By.NAME, "login_username")))
        p_field = driver.find_element(By.NAME, "login_password")
        u_field.send_keys(os.getenv("APC_USER"))
        p_field.send_keys(os.getenv("APC_PASS"))
        p_field.send_keys(Keys.ENTER)

        time.sleep(15) 
        save_path = f"APC_{name}.png"
        driver.save_screenshot(save_path)
        send_to_discord(ip, name, save_path)
        if os.path.exists(save_path): os.remove(save_path)
        print(f"✅ APC Done: {name}")
    except Exception as e:
        print(f"❌ APC Error {name}: {str(e)[:50]}")
    finally:
        driver.quit()

def run_apc_parallel():
    ups_list = {
        "10.99.0.201": "B1LGUPS", "10.99.0.202": "UPS_B1L1", "10.99.0.203": "UPS_B1L2",
        "10.99.0.204": "UPS_B1L3", "10.99.0.205": "B1_L4", "10.99.0.206": "UPS_B1L5",
        "10.99.0.207": "UPS_B1L6", "10.99.0.208": "UPS_B1L7", "10.99.0.210": "UPS_B1F9",
        "10.99.0.211": "UPSB1F10", "10.99.0.212": "UPSB1F11", "10.99.0.213": "UPSB1FG",
        "10.99.0.214": "UPSB2F1", "10.99.0.215": "B2_L2", "10.99.0.216": "UPSB2F3", "10.99.0.217": "UPSB3LF"
    }
    # รันพร้อมกันทีละ 2 ตัว เพื่อ RAM 4GB
    with ThreadPoolExecutor(max_workers=2) as executor:
        for ip, name in ups_list.items():
            executor.submit(check_single_apc, ip, name)
            time.sleep(2) # หน่วงเวลาตอนเริ่ม browser ตัวใหม่
