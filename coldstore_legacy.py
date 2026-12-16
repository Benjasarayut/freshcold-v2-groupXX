# ==============================================================================
# Program: ColdStore-v1 (Legacy Monolith System)
# Company: FreshLogistics Solutions Co., Ltd.
# Author: Dev Team (Circa 2018) - Last modified by somchai_dev 3 years ago
# WARNING: DO NOT TOUCH GLOBAL VARIABLES! SYSTEM WILL CRASH!
# ==============================================================================

import sys
import os
import json
import time
import datetime
import random

# --- GLOBAL STATE VARIABLES (TECHNICAL DEBT: HIGH COUPLING / ANTI-PATTERN) ---
global_inventory = {}       # Key: SKU/Batch, Value: Dict of product details
global_sensors = []         # List of sensor telemetry readings
global_system_logs = []     # Raw log lines
global_current_user = "admin"
global_is_locked = False
DATA_FILE_PATH = "coldstore_data.json"  # HARDCODED PATH

# --- MOCK PRESET DATA INITIALIZATION ---
def init_system_data():
    global global_inventory, global_sensors
    # จำลองข้อมูลตั้งต้นในคลังสินค้าควบคุมอุณหภูมิ (ยา, วัคซีน, อาหารสด)
    global_inventory = {
        "VAC-COV-001": {
            "name": "COVID-19 mRNA Vaccine Lot #A1",
            "category": "VACCINE",
            "quantity": 1200,
            "unit": "vial",
            "price_per_unit": 450.0,
            "zone_id": "FREEZER-Z1",
            "temp_min": -25.0,
            "temp_max": -18.0,
            "mfg_date": "2026-08-15",
            "base_expiry_date": "2027-02-15",
            "current_expiry_date": "2027-02-15",
            "degradation_penalty_hours": 0
        },
        "VAC-FLU-002": {
            "name": "Influenza Quadrivalent Vaccine Lot #B4",
            "category": "VACCINE",
            "quantity": 3500,
            "unit": "dose",
            "price_per_unit": 180.0,
            "zone_id": "CHILL-Z2",
            "temp_min": 2.0,
            "temp_max": 8.0,
            "mfg_date": "2026-09-01",
            "base_expiry_date": "2027-09-01",
            "current_expiry_date": "2027-09-01",
            "degradation_penalty_hours": 0
        },
        "INS-GLA-003": {
            "name": "Insulin Glargine Pen Cartridges",
            "category": "MEDICINE",
            "quantity": 800,
            "unit": "box",
            "price_per_unit": 620.0,
            "zone_id": "CHILL-Z2",
            "temp_min": 2.0,
            "temp_max": 8.0,
            "mfg_date": "2026-07-20",
            "base_expiry_date": "2028-07-20",
            "current_expiry_date": "2028-07-20",
            "degradation_penalty_hours": 0
        },
        "SAL-NOR-004": {
            "name": "Atlantic Salmon Premium Fillet",
            "category": "FOOD",
            "quantity": 450,
            "unit": "kg",
            "price_per_unit": 550.0,
            "zone_id": "FREEZER-Z1",
            "temp_min": -22.0,
            "temp_max": -18.0,
            "mfg_date": "2026-10-10",
            "base_expiry_date": "2027-04-10",
            "current_expiry_date": "2027-04-10",
            "degradation_penalty_hours": 0
        }
    }

# --- UNPROTECTED FILE PERSISTENCE (TECHNICAL DEBT: DATA CORRUPTION RISK) ---
def load_data_from_disk():
    global global_inventory
    # BAD PRACTICE: ไม่มี Fallback, พังทันทีถ้าไฟล์เสียหายหรือเป็น JSON เปล่า
    if os.path.exists(DATA_FILE_PATH):
        try:
            f = open(DATA_FILE_PATH, "r", encoding="utf-8")
            data = json.load(f)
            f.close()
            global_inventory = data
            print(">>> [SYSTEM] Loaded database from disk successfully.")
        except Exception as e:
            # BLIND EXCEPTION HANDLING
            print(">>> [ERROR] Failed to load json database:", e)
            print(">>> [ERROR] Starting with fallback in-memory data.")
            init_system_data()
    else:
        init_system_data()
        save_data_to_disk()

def save_data_to_disk():
    global global_inventory
    # TECHNICAL DEBT: Direct open('w') ไม่มี Atomic writing เสี่ยงไฟล์ 0 bytes เมื่อไฟดับ
    try:
        f = open(DATA_FILE_PATH, "w", encoding="utf-8")
        json.dump(global_inventory, f, indent=4)
        f.close()
    except Exception as e:
        print(">>> [CRITICAL] Failed to write data:", e)

# --- SPAGHETTI BUSINESS LOGIC INTERTWINED WITH UI ---
def process_inbound():
    global global_inventory
    print("\n=======================================================")
    print("             INBOUND SHIPMENT ENTRY (RECEIVING)        ")
    print("=======================================================")
    try:
        sku = input("Enter Product ID / Batch Code (e.g., VAC-NEW-005): ").strip().upper()
        if not sku:
            print("[!] Error: SKU cannot be empty!")
            return

        # ตรวจสอบซ้ำซ้อนแบบลูกทุ่ง
        if sku in global_inventory:
            print(f"[!] Warning: Product {sku} already exists! Updating stock instead.")
            add_qty = int(input("Enter additional quantity: "))
            # TECHNICAL DEBT: ไม่มี concurrency lock ถ้าสองคนกดพร้อมกัน ข้อมูลจะเพี้ยน
            global_inventory[sku]["quantity"] += add_qty
            save_data_to_disk()
            print(f"[+] Stock updated. New quantity: {global_inventory[sku]['quantity']}")
            return

        name = input("Product Name: ").strip()
        cat = input("Category (VACCINE / MEDICINE / FOOD): ").strip().upper()
        qty = int(input("Quantity: "))
        unit = input("Unit (vial / dose / box / kg): ").strip()
        price = float(input("Unit Price (THB): "))
        zone = input("Storage Zone (FREEZER-Z1 / CHILL-Z2 / AMBIENT-Z3): ").strip().upper()
        
        # กำหนด Temperature Boundaries แบบ Hardcoded If-Else
        if zone == "FREEZER-Z1":
            t_min, t_max = -25.0, -18.0
        elif zone == "CHILL-Z2":
            t_min, t_max = 2.0, 8.0
        else:
            t_min, t_max = 15.0, 25.0

        mfg = input("Manufacturing Date (YYYY-MM-DD): ").strip()
        exp = input("Base Expiry Date (YYYY-MM-DD): ").strip()

        # บันทึกลง Global Dict โดยตรง (No OOP / Domain Model)
        global_inventory[sku] = {
            "name": name,
            "category": cat,
            "quantity": qty,
            "unit": unit,
            "price_per_unit": price,
            "zone_id": zone,
            "temp_min": t_min,
            "temp_max": t_max,
            "mfg_date": mfg,
            "base_expiry_date": exp,
            "current_expiry_date": exp,
            "degradation_penalty_hours": 0
        }

        save_data_to_disk()
        print(f"\n[SUCCESS] Product {sku} - {name} received into {zone} successfully!")
    except ValueError as ve:
        # TECHNICAL DEBT: Poor user error recovery
        print("[!] Input conversion error:", ve)
    except Exception as ex:
        print("[!] Critical Failure during Inbound:", ex)

def process_outbound_order():
    global global_inventory
    print("\n=======================================================")
    print("             OUTBOUND ORDER ALLOCATION & DISPATCH      ")
    print("=======================================================")
    sku = input("Enter Product ID to dispatch: ").strip().upper()
    
    if sku not in global_inventory:
        print("[!] Error: Product not found in warehouse inventory!")
        return

    item = global_inventory[sku]
    print(f"--> Found: {item['name']}")
    print(f"--> Zone: {item['zone_id']} | On Hand: {item['quantity']} {item['unit']}")
    print(f"--> Current Expiry: {item['current_expiry_date']}")

    try:
        req_qty = int(input(f"Enter quantity to dispatch ({item['unit']}): "))
        if req_qty <= 0:
            print("[!] Quantity must be greater than zero.")
            return

        # BUG / RACE CONDITION: เช็คสต็อกแล้วหักลบทันทีโดยไม่มี Transaction Isolation
        if item["quantity"] >= req_qty:
            print("[*] Allocating items... Please wait.")
            time.sleep(0.5) # จำลองดีเลย์การประมวลผล
            item["quantity"] -= req_qty
            total_price = req_qty * item["price_per_unit"]
            save_data_to_disk()
            print(f"[SUCCESS] Dispatched {req_qty} {item['unit']}. Total Value: {total_price:,.2f} THB")
            print(f"Remaining stock: {item['quantity']} {item['unit']}")
        else:
            print(f"[REJECTED] Insufficient stock! Available: {item['quantity']}, Requested: {req_qty}")
    except ValueError:
        print("[!] Invalid quantity input.")

# --- SIMULATE IOT SENSOR INGESTION WITH FLAWED CONCURRENCY & LOGIC ---
def simulate_sensor_telemetry():
    global global_inventory, global_sensors
    print("\n=======================================================")
    print("       SIMULATING IOT EDGE SENSOR INGESTION (TELEMETRY) ")
    print("=======================================================")
    print("[*] Polling readings from warehouse sensors...")
    
    zones = ["FREEZER-Z1", "CHILL-Z2", "AMBIENT-Z3"]
    
    # จำลองเซนเซอร์ส่งข้อมูลดิบ 5 ครั้ง
    for i in range(1, 6):
        target_zone = random.choice(zones)
        
        # สุ่มให้อุณหภูมิปกติ หรือมีอุณหภูมิหลุดขอบเขต (Temperature Excursion)
        if target_zone == "FREEZER-Z1":
            # ปกติ -22, บางทีพุ่งขึ้นไป -14 (ตู้แช่เสีย)
            sim_temp = random.choice([-22.5, -20.1, -19.0, -14.2, -12.0])
            sim_humidity = random.uniform(65.0, 85.0)
        elif target_zone == "CHILL-Z2":
            # ปกติ 4.0, บางทีพุ่งขึ้นไป 11.5
            sim_temp = random.choice([3.5, 4.2, 5.0, 7.8, 11.5])
            sim_humidity = random.uniform(50.0, 70.0)
        else:
            sim_temp = random.uniform(18.0, 24.0)
            sim_humidity = random.uniform(40.0, 60.0)

        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        reading = {
            "reading_id": f"SENS-REC-{random.randint(1000, 9999)}",
            "zone_id": target_zone,
            "temperature": round(sim_temp, 2),
            "humidity": round(sim_humidity, 2),
            "timestamp": timestamp
        }
        
        global_sensors.append(reading)
        print(f" [Sensor Packet {i}] Zone: {target_zone} | Temp: {reading['temperature']} C | Humidity: {reading['humidity']}% at {timestamp}")

        # TIGHTLY COUPLED LOGIC: ตรวจสอบอุณหภูมิและดัดแปลงสินค้าใน inventory ทันทีในลูปเซนเซอร์!
        for sku, prod in global_inventory.items():
            if prod["zone_id"] == target_zone:
                # ตรวจสอบการละเมิดเกณฑ์
                if reading["temperature"] > prod["temp_max"]:
                    print(f"   [!] ALERT: Temperature Violation in {target_zone} for SKU {sku}!")
                    print(f"       Recorded: {reading['temperature']} C > Max Allowed: {prod['temp_max']} C")
                    # FLIGHTY/BUGGY PENALTY CALCULATION:
                    prod["degradation_penalty_hours"] += 24
                    print(f"       Penalized: +24 hrs degradation added to {sku}")
                elif reading["temperature"] < prod["temp_min"]:
                    print(f"   [!] ALERT: Under-cooling violation in {target_zone} for SKU {sku}!")

        time.sleep(0.3)

    save_data_to_disk()
    print("\n[+] Sensor telemetry batch processed. Database updated.")

# --- INVENTORY AUDIT & DISPLAY LOGIC ---
def view_inventory_status():
    global global_inventory
    print("\n" + "=" * 95)
    print(f"{'SKU':<13} | {'Product Name':<32} | {'Zone':<11} | {'Qty':<8} | {'Temp Range':<12} | {'Expiry'}")
    print("=" * 95)
    
    total_val = 0.0
    for sku, p in global_inventory.items():
        qty_str = f"{p['quantity']} {p['unit']}"
        temp_str = f"{p['temp_min']} to {p['temp_max']} C"
        print(f"{sku:<13} | {p['name'][:30]:<32} | {p['zone_id']:<11} | {qty_str:<8} | {temp_str:<12} | {p['current_expiry_date']}")
        total_val += (p["quantity"] * p["price_per_unit"])
        
        if p.get("degradation_penalty_hours", 0) > 0:
            print(f"   └─> [WARNING] Shelf-Life Penalty: {p['degradation_penalty_hours']} hrs accumulated!")

    print("=" * 95)
    print(f"Total Portfolio Value: {total_val:,.2f} THB")

# --- SPAGHETTI MAIN CONTROLLER MENU ---
def main_menu():
    load_data_from_disk()
    
    while True:
        print("\n" + "#" * 60)
        print("   FreshLogistics Solutions - ColdStore-v1 (Legacy Engine)")
        print("   Current User: " + global_current_user + " | Active DB: " + DATA_FILE_PATH)
        print("#" * 60)
        print(" [1] View Current Warehouse Inventory & Storage Status")
        print(" [2] Process Inbound Shipment (Receive Vaccines / Goods)")
        print(" [3] Process Outbound Order (Dispatch Stock)")
        print(" [4] Ingest & Simulate IoT Edge Temperature Telemetry")
        print(" [5] Force Emergency Data Sync to Disk")
        print(" [6] Exit System")
        print("#" * 60)
        
        choice = input("Enter choice (1-6): ").strip()
        
        if choice == "1":
            view_inventory_status()
        elif choice == "2":
            process_inbound()
        elif choice == "3":
            process_outbound_order()
        elif choice == "4":
            simulate_sensor_telemetry()
        elif choice == "5":
            save_data_to_disk()
            print("[+] Data manually synced to disk.")
        elif choice == "6":
            print("\nShutting down ColdStore-v1 legacy system. Goodbye.")
            save_data_to_disk()
            sys.exit(0)
        else:
            print("[!] Invalid option. Please enter 1-6.")

if __name__ == "__main__":
    main_menu()
