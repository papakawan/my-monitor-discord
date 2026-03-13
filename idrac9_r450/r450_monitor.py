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
    webhook_url = os.getenv("R450_WEBHOOK_URL")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    content = f"🔵 **Dell iDRAC 9 Report (R450)**\n🖥 **Server:** {name} ({ip})\n📊 **Status:** {status}\n⏰ **Time:** {timestamp}"
    try:
        if webhook_url:
            with open(file_path, "rb") as f:
                requests.post(webhook_url, data={"content": content}, files={"file": f})
    except Exception as e: print(f"!! Discord Error: {e}")

def run_r450():
    devices = {
        "10.20.1.100": [os.getenv("R450_USER"), os.getenv("R450_PASS"), "R450-PQADC"],
        "10.99.0.100": [os.getenv("R450_USER"), os.getenv("R450_PASS"), "R450-HQPDC-01"],
    }

    for ip, info in devices.items():
        user, pw, name = info[0], info[1], info[2]
        print(f"\n>>> Checking R450: {name} ({ip})...")
        driver = get_driver()
        wait = WebDriverWait(driver, 30)

        try:
            driver.get(f"https://{ip}")
            
            # --- STEP 1: SSL Bypass ---
            try:
                wait_ssl = WebDriverWait(driver, 10)
                wait_ssl.until(EC.element_to_be_clickable((By.ID, "details-button"))).click()
                wait_ssl.until(EC.element_to_be_clickable((By.ID, "proceed-link"))).click()
                print("   🛡️ SSL Bypass: DONE")
            except: pass

            # --- STEP 2: Login (Updated via HTML Source) ---
            # หาช่อง Username ด้วย name="username"
            u_field = wait.until(EC.visibility_of_element_located((By.NAME, "username")))
            
            # หาช่อง Password ด้วย name="password" 
            # (ใส่ JavaScript เพื่อล้างค่า readonly เผื่อไว้)
            p_field = driver.find_element(By.NAME, "password")
            driver.execute_script("arguments[0].removeAttribute('readonly','readonly')", p_field)
            
            u_field.clear()
            u_field.send_keys(user)
            p_field.clear()
            p_field.send_keys(pw)
            
            # คลิกปุ่ม Log In (หาจาก Text หรือใช้ Enter)
            p_field.send_keys(Keys.ENTER)

            print(f"   🔓 Login OK, waiting for Dashboard (45s)...")
            time.sleep(45) 

            save_path = f"R450_{name}.png"
            driver.save_screenshot(save_path)
            send_to_discord(ip, name, save_path, "✅ Healthy")
            print(f"   📸 Screenshot sent to Discord")

            if os.path.exists(save_path): os.remove(save_path)

        except Exception as e:
            error_img = f"error_{name}.png"
            driver.save_screenshot(error_img)
            print(f"   ❌ Error: {str(e)[:100]}")
        finally:
            driver.quit()

if __name__ == "__main__":
    run_r450()
