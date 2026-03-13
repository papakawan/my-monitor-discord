import os
import time
import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '../.env'))

HOSTNAMES = {
    "10.20.252.200": "pq-dc-sub_cppm",
    "10.40.1.1": "hq-h6-pub_cppm",
    "10.40.1.11": "Aruba AirWave",
    "10.40.1.4": "Aruba MM"
}

def get_driver(is_mm=False):
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--ignore-certificate-errors')
    options.add_argument('--ignore-ssl-errors')
    options.add_argument("--window-size=1920,1080")
    
    # เพิ่ม Options เพื่อแก้ปัญหาหน้าขาวใน Docker โดยเฉพาะ
    options.add_argument('--disable-gpu')
    options.add_argument('--hide-scrollbars')
    options.add_argument('--disable-notifications')
    options.add_argument('--disable-features=IsolateOrigins,site-per-process')
    
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")
    
    if is_mm:
        options.add_argument('--ssl-version-max=tls1.2')
        options.add_argument('--disable-ssl-decreased-security-check')
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def send_to_discord(webhook_url, hostname, ip, title_suffix, file_path):
    if not webhook_url or not os.path.exists(file_path): return
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = {"content": f"📡 **Aruba: {hostname}** ({ip})\n📊 **Status:** {title_suffix}\n⏰ {timestamp}"}
    try:
        with open(file_path, "rb") as f:
            requests.post(webhook_url, data=payload, files={"file": f})
    except Exception as e: print(f"!! Discord Error: {e}")

def bypass_privacy(driver):
    try:
        if "details-button" in driver.page_source:
            driver.find_element(By.ID, "details-button").click()
            time.sleep(2)
            driver.find_element(By.ID, "proceed-link").click()
    except: pass

def monitor_cppm(ip, user, pw, webhook):
    hostname = HOSTNAMES.get(ip, ip)
    print(f"\n🔍 [CPPM] Checking: {hostname} ({ip})")
    driver = get_driver()
    try:
        driver.get(f"https://{ip}/tips/tipsLogin.action")
        time.sleep(8)
        bypass_privacy(driver)
        driver.find_element(By.NAME, "username").send_keys(user)
        driver.find_element(By.NAME, "password").send_keys(pw)
        driver.find_element(By.NAME, "password").send_keys(Keys.ENTER)
        time.sleep(15)
        fname = f"cppm_{ip.replace('.','_')}.png"
        driver.save_screenshot(fname)
        send_to_discord(webhook, hostname, ip, "Dashboard Overview", fname)
        if os.path.exists(fname): os.remove(fname)
        print(f"✅ {hostname} Done!")
    except Exception as e: print(f"⚠️ {hostname} Error: {str(e)[:50]}")
    finally: driver.quit()

def monitor_airwave(ip, user, pw, webhook):
    hostname = HOSTNAMES.get(ip, ip)
    print(f"\n🔍 [AirWave] Checking: {hostname} ({ip})")
    driver = get_driver()
    try:
        driver.get(f"https://{ip}/")
        time.sleep(15)
        bypass_privacy(driver)
        
        # AirWave Login Fix
        u_field = driver.find_element(By.CSS_SELECTOR, "input[type='text']")
        u_field.send_keys(user)
        p_field = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
        p_field.send_keys(pw)
        p_field.send_keys(Keys.ENTER)
        
        time.sleep(30)
        fname = "airwave.png"
        driver.save_screenshot(fname)
        send_to_discord(webhook, hostname, ip, "Home Overview", fname)
        if os.path.exists(fname): os.remove(fname)
        print(f"✅ {hostname} Done!")
    except Exception as e: print(f"⚠️ {hostname} Error: {str(e)[:100]}")
    finally: driver.quit()

def monitor_mm(ip, user, pw, webhook):
    hostname = HOSTNAMES.get(ip, ip)
    print(f"\n🔍 [MM] Checking: {hostname} ({ip})")
    driver = get_driver(is_mm=True)
    try:
        driver.get(f"https://{ip}:4343/")
        time.sleep(10)
        bypass_privacy(driver)
        
        # Login
        driver.find_element(By.NAME, "uid").send_keys(user)
        driver.find_element(By.NAME, "passwd").send_keys(pw)
        driver.find_element(By.NAME, "passwd").send_keys(Keys.ENTER)
        
        time.sleep(5)
        try: driver.switch_to.alert.accept()
        except: pass

        print("   - Forcing Dashboard render (Hard Reset UI)...")
        # ท่าไม้ตาย 1: รอจนกว่า API หลักจะส่งเลขมา
        time.sleep(45) 

        # ท่าไม้ตาย 2: สั่ง JavaScript บังคับให้หน้าเว็บวาดรูปใหม่ (Force Repaint)
        driver.execute_script("""
            window.scrollTo(0, 10);
            window.scrollTo(0, 0);
            document.body.style.zoom = '99%';
            setTimeout(() => { document.body.style.zoom = '100%'; }, 500);
        """)
        
        # ท่าไม้ตาย 3: คลิกที่เมนู Dashboard ซ้ำๆ (ถ้ามี)
        try:
            driver.execute_script("document.querySelector('.sub-header-item').click();")
        except: pass
        
        print("   - Waiting for graphs (Final 30s)...")
        time.sleep(30)

        # ท่าไม้ตาย 4: ก่อนถ่ายรูป สั่งคลิกหน้าจอหนึ่งทีเพื่อเรียก Focus
        ActionChains(driver).move_by_offset(100, 100).click().perform()

        fname = "mm.png"
        driver.save_screenshot(fname)
        send_to_discord(webhook, hostname, ip, "Dashboard Overview", fname)
        if os.path.exists(fname): os.remove(fname)
        print(f"✅ {hostname} Done!")
    except Exception as e: print(f"⚠️ {hostname} Error: {str(e)[:150]}")
    finally: driver.quit()

def start():
    user = os.getenv("ARUBA_USER")
    pw = os.getenv("ARUBA_PASS")
    webhook = os.getenv("ARUBA_WEBHOOK_URL")
    cppm_ips = os.getenv("CPPM_IPS", "").split(",")
    for ip in cppm_ips:
        if ip.strip(): monitor_cppm(ip.strip(), user, pw, webhook)
    if os.getenv("AIRWAVE_IP"): monitor_airwave(os.getenv("AIRWAVE_IP"), user, pw, webhook)
    if os.getenv("MM_IP"): monitor_mm(os.getenv("MM_IP"), user, pw, webhook)

if __name__ == "__main__":
    start()
