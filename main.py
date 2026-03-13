import sys, os, time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

# เพิ่ม Path
sys.path.append(os.path.join(os.getcwd(), 'ilo4'))
sys.path.append(os.path.join(os.getcwd(), 'idrac8_9'))
sys.path.append(os.path.join(os.getcwd(), 'idrac9_r450'))
sys.path.append(os.path.join(os.getcwd(), 'apc_ups'))
sys.path.append(os.path.join(os.getcwd(), 'hpe_3par'))
sys.path.append(os.path.join(os.getcwd(), 'cisco_cimc'))

from hp_monitor import run_monitor as run_hp
from dell_monitor import check_idrac as run_idrac8
from r450_monitor import run_r450 as run_idrac9
from apc_ups.apc_monitor import run_apc_parallel as run_apc
from storage_monitor import run_3par_monitor as run_3par
from cimc_monitor import start as run_cisco

def start_safe_job():
    print(f"\n🚀 [{datetime.now().strftime('%H:%M:%S')}] --- เริ่มตรวจสอบ (Safe Mode สำหรับ RAM 4GB) ---", flush=True)
    
    # 1. รันกลุ่ม Dell และ HP แบบ Sequential (ทีละแบรนด์) เพื่อประหยัด RAM
    print("\n[STEP 1] Checking Servers (Dell & HP)...")
    try: run_idrac9()
    except Exception as e: print(f"Error R450: {e}")
    
    try: run_idrac8()
    except Exception as e: print(f"Error R730: {e}")
    
    try: run_hp()
    except Exception as e: print(f"Error HP: {e}")

    #เพิ่มการรัน Cisco (ต่อท้ายกลุ่ม Server) ---
    print("\n[STEP 1.5] Checking Cisco CIMC Servers...")
    try: run_cisco()
    except Exception as e: print(f"Error Cisco: {e}")

    # 2. รัน APC 16 ตัวแบบขนานกลุ่มเล็ก (ครั้งละ 2 เครื่อง)
    print("\n[STEP 2] Checking APC UPS (16 units - Batch of 2)...")
    try: run_apc()
    except Exception as e: print(f"Error APC: {e}")

    print(f"\n✨ [{datetime.now().strftime('%H:%M:%S')}] --- จบการทำงานทุกรายการ ---", flush=True)

    # 3. รัน 3PAR ต่อท้าย
    print("\n[STEP 3] Checking HPE 3PAR Storage...")
    try: run_3par()
    except Exception as e: print(f"Error 3PAR: {e}")

    print(f"\n✨ [{datetime.now().strftime('%H:%M:%S')}] --- จบการทำงานทุกรายการ ---", flush=True)

if __name__ == "__main__":
    target_hours = ["07:00", "12:00", "15:00"]
    last_run = ""
    
    start_safe_job() # รันทดสอบทันที

    while True:
        now = datetime.now().strftime("%H:%M")
        if now in target_hours and now != last_run:
            start_safe_job()
            last_run = now
        time.sleep(30)
