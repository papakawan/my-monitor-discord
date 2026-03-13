import os, time, requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime

def get_driver():
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--ignore-certificate-errors')
    options.add_argument('--allow-insecure-localhost')
    options.add_argument("--window-size=1920,1080")
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def send_to_discord(ip, name, file_path, status):
    webhook_url = os.getenv("DELL_WEBHOOK_URL")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    content = f"🔴 **Dell iDRAC 8 Report (R730)**\n🖥 **Server:** {name} ({ip})\n📊 **Status:** {status}\n⏰ **Time:** {timestamp}"
    try:
        if webhook_url:
            with open(file_path, "rb") as f:
                requests.post(webhook_url, data={"content": content}, files={"file": f})
        else:
            print(f"!! Error: DELL_WEBHOOK_URL not found for {name}")
    except Exception as e:
        print(f"!! Discord Error for {name}: {e}")

def check_idrac():
    # รายชื่อเครื่อง R730 ของคุณ
    devices = {
        "10.99.3.87": "GLO-HQESXi7",
        "10.99.3.88": "GLO-HQESXi8",
        "10.99.3.89": "GLO-HQESXi9",
        "10.20.1.87": "GLO-PQESXi3",
        "10.20.1.88": "GLO-PQESXi4",
        "10.20.1.89": "GLO-PQESXi5",
    }

    user = os.getenv("R730_USER")
    pw = os.getenv("R730_PASS")

    for ip, name in devices.items():
        print(f"\n>>> Checking R730: {name} ({ip})...")
        driver = get_driver()
        wait = WebDriverWait(driver, 30)
        wait_ssl = WebDriverWait(driver, 10)

        try:
            driver.get(f"https://{ip}")
            
            # --- STEP 1: Bypass SSL Warning ---
            try:
                adv_button = wait_ssl.until(EC.element_to_be_clickable((By.ID, "details-button")))
                adv_button.click()
                proceed_link = wait_ssl.until(EC.element_to_be_clickable((By.ID, "proceed-link")))
                proceed_link.click()
                print(f"   🛡️ SSL Bypassed")
            except:
                pass

            # --- STEP 2: Login (Updated via HTML Source) ---
            # iDRAC 8 ใช้ id="user" และ id="password"
            u_field = wait.until(EC.visibility_of_element_located((By.ID, "user")))
            p_field = driver.find_element(By.ID, "password")

            u_field.clear()
            u_field.send_keys(user)
            p_field.clear()
            p_field.send_keys(pw)
            
            # คลิกปุ่ม Submit (<a> id="btnOK")
            submit_btn = driver.find_element(By.ID, "btnOK")
            submit_btn.click()

            print(f"   🔓 Login OK, waiting for Dashboard (40s)...")
            time.sleep(40) 

            save_path = f"DELL_R730_{name}.png"
            driver.save_screenshot(save_path)
            
            send_to_discord(ip, name, save_path, "✅ Healthy")
            print(f"   📸 Screenshot sent to Discord")

            if os.path.exists(save_path):
                os.remove(save_path)

        except Exception as e:
            # เก็บภาพ Error ไว้ดูถ้าตัวไหนไม่ผ่าน
            error_path = f"error_R730_{name}.png"
            driver.save_screenshot(error_path)
            print(f"   ❌ Error: {str(e).splitlines()[0]}")
        finally:
            driver.quit()

if __name__ == "__main__":
    check_idrac()
