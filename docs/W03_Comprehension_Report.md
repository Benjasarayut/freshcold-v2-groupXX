# W03 — Program Comprehension & Code Smell Report

**โครงการ:** FreshCold-v2 (ระบบมรดก ColdStore-v1)  
**รายวิชา:** ENGSE209 Software Evolution & Maintenance — LAB-ENGSE209-W03  
**Repository:** `Benjasarayut/freshcold-v2-groupXX` · สาขา `docs/w03-comprehension-analysis` → `develop`  
**ไฟล์ที่วิเคราะห์:** `coldstore_legacy.py` (331 บรรทัด ยังไม่ถูกแก้ไขตั้งแต่ baseline `v1.0.0-baseline` / commit `8f00f6d`)  
**ทีม (Group XX):** เบจศรายุทธ น้อยอุบล (PM) · ธาวัน ทิพคุณ (Tech Lead) · อติโรจน์ กุหลั่น (QA) · ชนสรณ์ บุตรถา (Core Developer)

> หมายเลขบรรทัดทั้งหมดในรายงานนี้อ้างอิง `coldstore_legacy.py` ที่ baseline `8f00f6d`

---

## 1. System Execution Summary (Situation Model)

**Situation Model** คือการอธิบายว่าโปรแกรมทำอะไรในโลกจริงของโดเมน (คลังสินค้าควบคุมอุณหภูมิสำหรับยาและอาหาร) แทนการอธิบายว่าโค้ดเขียนอย่างไร สิ่งหลักในระบบ ColdStore-v1 คือ **ล็อตสินค้า (SKU/Batch)** ซึ่งถูกรับเข้าโซนที่มีช่วงอุณหภูมิกำหนด ถูกเฝ้าดูด้วยเซนเซอร์ และถูกจ่ายออกให้ลูกค้าในที่สุด

**การเริ่มระบบ (`main_menu()` L294 → `load_data_from_disk()` L87–104):** ถ้ามีไฟล์ `coldstore_data.json` ระบบจะโหลดเข้า `global_inventory` ถ้าไม่มี `init_system_data()` (L24–84) จะสร้างล็อตจำลอง 4 รายการ (วัคซีน COVID-19, วัคซีนไข้หวัดใหญ่, อินซูลิน, ปลาแซลมอนแช่แข็ง) แล้วบันทึกลงดิสก์ทันที

| เมนู | ฟังก์ชัน (บรรทัด) | สถานการณ์ในโลกจริง | ผลต่อ `global_inventory` | บันทึกลงดิสก์ |
|---|---|---|---|---|
| [1] View Inventory | `view_inventory_status()` L274–291 | ผู้จัดการคลังดูสต็อก โซน ช่วงอุณหภูมิ วันหมดอายุ และมูลค่ารวมของทุกล็อต | อ่านอย่างเดียว | ไม่ |
| [2] Inbound Shipment | `process_inbound()` L117–178 | ล็อตใหม่เข้าคลังและถูกจัดเข้าโซน หรือเพิ่มจำนวนให้ล็อตเดิม | เขียน: เพิ่มจำนวน (L133) หรือสร้างล็อตใหม่ (L157) | ใช่ (L134 / L172) |
| [3] Outbound Order | `process_outbound_order()` L180–214 | หยิบสินค้าตามคำสั่งซื้อแล้วจ่ายออก ตรวจสต็อกก่อนแล้วจึงตัดยอด | เขียน: `quantity -= req_qty` ผ่านตัวแปร alias `item` (L206) | ใช่ (L208) |
| [4] IoT Telemetry | `simulate_sensor_telemetry()` L217–271 | อ่านค่าเซนเซอร์สุ่ม 5 ครั้ง ถ้าโซนใดร้อนเกิน ทุกล็อตในโซนนั้นถูกปรับโทษอายุ +24 ชั่วโมง | เขียน: `degradation_penalty_hours += 24` (L263) | ใช่ (L270) |
| [5] Force Sync | `save_data_to_disk()` L106–114 | ผู้ปฏิบัติงานสั่งบันทึกข้อมูลทันที เช่น ก่อนไฟดับ | อ่าน (แปลงเป็น JSON) | ใช่ (L321) |
| [6] Exit | `main_menu()` L323–326 | ปิดระบบอย่างปลอดภัย | อ่าน (แปลงเป็น JSON) | ใช่ (L325) |

**ช่องว่างระหว่าง Situation Model กับโค้ด (พบระหว่างอ่านโค้ด):**

- โทษอายุสินค้า (penalty) **ไม่ได้** ไปปรับ `current_expiry_date` ล็อตที่ควรหมดอายุแล้วจึงยังจ่ายออกได้
- ไม่มีฟังก์ชันลบล็อต ล็อตที่สต็อกเป็นศูนย์ค้างอยู่ใน dictionary ตลอดไป
- กรณีเย็นเกิน (L265–266) แค่พิมพ์คำเตือน ไม่บันทึกอะไรเลย ทั้งที่การแช่แข็งเกินก็ทำให้วัคซีนเสียได้
- ค่าจากเซนเซอร์ (`global_sensors`) อยู่ในหน่วยความจำเท่านั้นและหายเมื่อปิดโปรแกรม จึงไม่มีประวัติอุณหภูมิไว้ตรวจสอบย้อนหลัง
- เมนู [2] รับจำนวนเพิ่มที่**ติดลบ**ได้ ทำให้สต็อกต่ำกว่าศูนย์ (แสดงไว้ในหัวข้อ 2.4)

---

## 2. Dynamic Program Slicing (VS Code Debugger)

### 2.1 การตั้งค่า Debug

ไฟล์ `.vscode/launch.json` ต้องใช้ console แบบ `integratedTerminal` เพราะโปรแกรมรับค่าจากคีย์บอร์ดด้วย `input()`

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Debug ColdStore-v1",
      "type": "debugpy",
      "request": "launch",
      "program": "${workspaceFolder}/coldstore_legacy.py",
      "console": "integratedTerminal",
      "cwd": "${workspaceFolder}"
    }
  ]
}
```

### 2.2 จุด Breakpoint

| BP | บรรทัด | ฟังก์ชัน | เหตุผล |
|---|---|---|---|
| BP1 | **L123** | `process_inbound()` | บรรทัดแรกที่รับค่า (`sku = input(...)`) จุดเริ่มของ slice ข้อมูลขาเข้า |
| BP2 | **L206** | `process_outbound_order()` | บรรทัดตัดสต็อก `item["quantity"] -= req_qty` |
| BP3 | **L256** | `simulate_sensor_telemetry()` | ลูปตรวจอุณหภูมิของทุกล็อต (`for sku, prod in global_inventory.items()`) |
| (เพิ่มเติม) | L157, L263 | inbound / telemetry | ดู dictionary ก่อนเพิ่มล็อตใหม่ และจังหวะที่ถูกบวก penalty |

### 2.3 สถานการณ์ทดสอบ

ลบไฟล์ `coldstore_data.json` ก่อนเริ่ม เพื่อให้ระบบเริ่มจากล็อตจำลอง 4 รายการ

| ขั้น | เมนู | ข้อมูลที่ป้อน |
|---|---|---|
| 1 | 2 | `VAC-NEW-005`, `Hepatitis B Vaccine Lot #C2`, `VACCINE`, `500`, `vial`, `320`, `CHILL-Z2`, `2026-11-01`, `2027-11-01` |
| 2 | 3 | `VAC-COV-001`, `200` |
| 3 | 4 | (ค่าเซนเซอร์สุ่ม) |
| 4 | 2 | `VAC-NEW-005`, `-600` (เพิ่มจำนวนแบบติดลบ) |
| 5 | 6 | ออกจากระบบ |

### 2.4 สถานะของ `global_inventory` ที่สังเกตได้ (quantity / penalty ชั่วโมง)

| จุดที่หยุด | Call Stack | ตัวแปรสำคัญ | VAC-COV-001 | VAC-FLU-002 | INS-GLA-003 | SAL-NOR-004 | VAC-NEW-005 |
|---|---|---|---|---|---|---|---|
| BP1 L123 (ขั้น 1) | `main_menu:315` → `process_inbound:123` | — | 1200 / 0 | 3500 / 0 | 800 / 0 | 450 / 0 | *(ยังไม่มี)* |
| L157 (ขั้น 1) | `main_menu:315` → `process_inbound:157` | `sku='VAC-NEW-005'`, `qty=500`, `zone='CHILL-Z2'` | 1200 / 0 | 3500 / 0 | 800 / 0 | 450 / 0 | *(ยังไม่มี)* |
| BP2 L206 (ขั้น 2) | `main_menu:317` → `process_outbound_order:206` | `sku='VAC-COV-001'`, `req_qty=200`, `item['quantity']=1200` | 1200 / 0 | 3500 / 0 | 800 / 0 | 450 / 0 | 500 / 0 |
| BP3 L256, i=1 (ขั้น 3) | `main_menu:319` → `simulate_sensor_telemetry:256` | `target_zone='CHILL-Z2'`, temp `4.2` | **1000** / 0 | 3500 / 0 | 800 / 0 | 450 / 0 | 500 / 0 |
| L263, i=2 | `main_menu:319` → `simulate_sensor_telemetry:263` | `target_zone='FREEZER-Z1'`, temp `-12.0` > max `-18.0` | 1000 / 0 → **24** | 3500 / 0 | 800 / 0 | 450 / 0 → **24** | 500 / 0 |
| L263, i=5 | `main_menu:319` → `simulate_sensor_telemetry:263` | `target_zone='FREEZER-Z1'`, temp `-12.0` | 1000 / 24 → **48** | 3500 / 0 | 800 / 0 | 450 / 24 → **48** | 500 / 0 |
| L133 (ขั้น 4) | `main_menu:315` → `process_inbound:133` | `sku='VAC-NEW-005'`, `add_qty=-600` | 1000 / 48 | 3500 / 0 | 800 / 0 | 450 / 48 | 500 → **-100** |

*ค่าเซนเซอร์เป็นค่าสุ่ม เมื่อรันใน VS Code โซนและอุณหภูมิจะต่างจากตารางนี้ แต่รูปแบบการเปลี่ยนแปลงของข้อมูลเหมือนกัน*

**ข้อค้นพบจาก Dynamic Slice**

1. **Slice ของ `item["quantity"]` ที่ L206:** L295 → L87–104 (โหลดหรือสร้างข้อมูล) → L185 `sku` → L187 → **L191 `item = global_inventory[sku]`** → L197 `req_qty` → L203 → L206 เนื่องจาก `item` เป็นเพียง alias (อ้างอิงวัตถุเดียวกัน) การแก้ไขที่ L206 จึงเปลี่ยน `global_inventory` โดยตรง ทั้งที่โค้ดไม่มีบรรทัด `global_inventory[...] = ...` เลย
2. **Slice ของ `degradation_penalty_hours`:** ค่าเปลี่ยนผ่าน alias `prod` ที่ L263 ภายในลูป L256 ค่าที่อ่านได้ครั้งเดียวทำให้**ทุกล็อตในโซนนั้นถูกบวก +24 ชั่วโมงพร้อมกัน** รวมถึงล็อตที่ไม่ได้อยู่ใกล้ตู้ที่เสียด้วย
3. **ยืนยันบั๊ก:** เมนู [2] ที่ป้อน `add_qty=-600` ทำให้สต็อกเป็น **-100** (L131 ไม่มีการตรวจค่า และ L133 เขียนลงไปตรง ๆ) และค่านี้ถูกบันทึกลงดิสก์ที่ L134

### 2.5 หลักฐาน (ภาพหน้าจอ)

- Variables Panel + Call Stack ที่ BP1 (L123)
- Variables Panel + Call Stack ที่ BP2 (L206) โดยกางดู `global_inventory`
- Variables Panel + Call Stack ที่ BP3 (L256) โดยกางดู `global_inventory`

*(แนบภาพหน้าจอไว้ในรายงานที่ส่ง LMS)*

---

## 3. Static Data-Flow Tracing — Variable Usage Matrix

**ประเภทการเข้าถึง:** R = Read (อ่าน) · W = Write (เขียน/แก้ไข) · D = Delete (ลบ)

### 3.1 `global_inventory`

| # | ฟังก์ชัน | บรรทัด | การเข้าถึง | โค้ด | ผลข้างเคียง (Side Effects) |
|---|---|---|---|---|---|
| 1 | *(ระดับโมดูล)* | 16 | W | `global_inventory = {}` | สถานะร่วมถูกสร้างตั้งแต่ import ทุกฟังก์ชันจึงผูกกับตัวแปรนี้ |
| 2 | `init_system_data()` | 25, 27–84 | W | `global global_inventory` + กำหนดค่าใหม่เป็นล็อตจำลอง 4 รายการ | ข้อมูลเดิมถูกแทนที่ทั้งหมด ถ้าถูกเรียกหลังโหลดไฟล์ผิดพลาด ข้อมูลจริงจะถูกแทนด้วยข้อมูลจำลอง |
| 3 | `load_data_from_disk()` | 88, 95 | W | `global_inventory = data` | เชื่อ JSON ทั้งหมดโดยไม่ตรวจโครงสร้าง ไฟล์ว่างหรือผิดรูปแบบทำให้โค้ดส่วนอื่นพังด้วย `KeyError` ภายหลัง |
| 4 | `save_data_to_disk()` | 107, 111 | R | `json.dump(global_inventory, f)` | เขียนทับทั้งไฟล์ทุกครั้ง ถ้าโปรแกรมพังระหว่างเขียน ไฟล์จะเสีย |
| 5 | `process_inbound()` | 129 | R | `if sku in global_inventory` | ใช้ตัดสินว่าจะเพิ่มจำนวนหรือสร้างล็อตใหม่ |
| 6 | `process_inbound()` | 133 | W | `global_inventory[sku]["quantity"] += add_qty` | รับค่าติดลบได้ ไม่มี lock และบันทึกทันที (L134) |
| 7 | `process_inbound()` | 135 | R | พิมพ์จำนวนใหม่ | — |
| 8 | `process_inbound()` | 157–170 | W | `global_inventory[sku] = {...}` | เพิ่มล็อตโดยไม่ตรวจวันที่หรือโซน โซนที่ไม่รู้จักจะได้ช่วงอุณหภูมิห้อง 15–25 °C โดยไม่มีคำเตือน (L150–151) |
| 9 | `process_outbound_order()` | 187 | R | `if sku not in global_inventory` | — |
| 10 | `process_outbound_order()` | 191 | R | `item = global_inventory[sku]` | สร้าง alias การแก้ `item` ทุกครั้งต่อจากนี้คือการแก้ `global_inventory` |
| 11 | `process_outbound_order()` | 203 | R (ผ่าน `item`) | `if item["quantity"] >= req_qty` | เป็นแบบ check-then-act มีช่องว่างของ race condition ระหว่างตรวจกับตัดยอด |
| 12 | `process_outbound_order()` | 206 | W (ผ่าน `item`) | `item["quantity"] -= req_qty` | ทำงานหลัง sleep 0.5 วินาที (L205) ผู้ใช้สองคนจึงผ่านการตรวจพร้อมกันได้ บันทึกที่ L208 |
| 13 | `simulate_sensor_telemetry()` | 218, 256 | R | `for sku, prod in global_inventory.items()` | ตรรกะทางธุรกิจทำงานอยู่ในลูปเซนเซอร์ |
| 14 | `simulate_sensor_telemetry()` | 263 | W (ผ่าน `prod`) | `prod["degradation_penalty_hours"] += 24` | ปรับโทษทุกล็อตในโซน แต่ไม่ปรับวันหมดอายุ บันทึกที่ L270 |
| 15 | `view_inventory_status()` | 275, 281 | R | `for sku, p in global_inventory.items()` | อ่านอย่างเดียว |
| — | *(ทั้งไฟล์)* | — | **D: ไม่มี** | — | ระบบไม่มีเส้นทางลบข้อมูล ล็อตที่สต็อกเป็นศูนย์หรือติดลบไม่เคยถูกลบออก |

**สรุป:** `global_inventory` ถูกใช้ที่ระดับโมดูลและใน 7 ฟังก์ชัน (15 จุด: W 7 จุด, R 8 จุด, D 0 จุด) มีการเขียน 3 จุด (L133, L206, L263) ที่แก้ฟิลด์ข้างใน หรือแก้ผ่าน alias `item` / `prod` การค้นหาคำว่า `global_inventory =` อย่างเดียวจึงหาไม่เจอ

### 3.2 `DATA_FILE_PATH`

| # | ฟังก์ชัน | บรรทัด | การเข้าถึง | โค้ด | ผลข้างเคียง (Side Effects) |
|---|---|---|---|---|---|
| 1 | *(ระดับโมดูล)* | 21 | W | `DATA_FILE_PATH = "coldstore_data.json"` | เป็น relative path ที่ hard-code ไว้ ไฟล์ข้อมูลจึงขึ้นกับโฟลเดอร์ที่ใช้รันโปรแกรม |
| 2 | `load_data_from_disk()` | 90 | R | `os.path.exists(DATA_FILE_PATH)` | ถ้ารันจากโฟลเดอร์อื่น ระบบจะสร้างฐานข้อมูลจำลองใหม่ในโฟลเดอร์นั้น |
| 3 | `load_data_from_disk()` | 92 | R | `open(DATA_FILE_PATH, "r")` | เปิดไฟล์โดยไม่ใช้ `with` ถ้า `json.load` ผิดพลาด ไฟล์จะค้างเปิดอยู่ |
| 4 | `save_data_to_disk()` | 110 | R | `open(DATA_FILE_PATH, "w")` | โหมด `"w"` ล้างไฟล์ให้ว่าง**ก่อน**เขียน (ไม่ใช่ atomic write) |
| 5 | `main_menu()` | 300 | R | แสดงที่หัวเมนู | เปิดเผย path ภายในของไฟล์ให้ผู้ใช้เห็น |
| — | *(ทั้งไฟล์)* | — | **D: ไม่มี** | — | เป็นค่าคงที่แค่ตามธรรมเนียมการตั้งชื่อ Python ไม่ได้ป้องกันการเปลี่ยนค่า |

---

## 4. Code Smell Inventory

ชื่อ Code Smell อ้างอิงตาม Martin Fowler, *Refactoring* (2nd ed.)

| รหัส | Code Smell | ตำแหน่ง (ฟังก์ชัน : บรรทัด) | หลักฐาน | ผลกระทบหากไม่แก้ไข | ระดับ |
|---|---|---|---|---|---|
| SMELL-01 | **Global Data** | โมดูล L16–21; คำสั่ง `global` ที่ L25, 88, 107, 118, 181, 218, 275 | 7 ฟังก์ชันใช้และแก้ `global_inventory` ร่วมกัน | ทำ Unit Test แยกฟังก์ชันไม่ได้ ฟังก์ชันใดก็ทำข้อมูลเสียได้ และ PyTest ต้องรีเซ็ตสถานะก่อนทุกเทสต์ | High |
| SMELL-02 | **Long Method** | `process_inbound()` L117–178 (62 บรรทัด); `simulate_sensor_telemetry()` L217–271 (55 บรรทัด) | ฟังก์ชันเดียวทำทั้งรับค่า ตรวจค่า กฎธุรกิจ จับคู่โซน และบันทึกไฟล์ | เข้าใจยากและทดสอบยาก แก้จุดหนึ่งเสี่ยงกระทบจุดอื่น | High |
| SMELL-03 | **Mutable Data** (แก้ผ่าน alias / race) | `process_outbound_order()` L191, L203–206; `process_inbound()` L131–133 | alias `item` ถูกแก้หลัง `time.sleep(0.5)`; รับ `add_qty` ติดลบ | จ่ายสินค้าซ้ำซ้อนและสต็อกติดลบ (เห็นค่า -100 ในหัวข้อ 2.4) ข้อมูลสต็อกไม่ตรงกับของจริงในคลัง | Critical |
| SMELL-04 | **Blind Exception Handling** (*Catch-all*) | `load_data_from_disk()` L97–101; `save_data_to_disk()` L113–114; `process_inbound()` L177–178 | `except Exception` แค่พิมพ์ข้อความแล้วทำงานต่อ | ถ้า JSON เสีย ระบบเปลี่ยนไปใช้ข้อมูลจำลองเงียบ ๆ และการบันทึกครั้งถัดไปจะ**เขียนทับฐานข้อมูลจริง** การบันทึกล้มเหลวก็แค่พิมพ์ข้อความ | Critical |
| SMELL-05 | **Primitive Obsession** | `process_inbound()` L157–170; `init_system_data()` L27–84; วันที่ L153–154 | ล็อตเป็น dict ธรรมดา วันที่ โซน และหมวดหมู่เป็นข้อความอิสระ | พิมพ์ key ผิดทำให้เกิด `KeyError` วันที่ไม่ถูกตรวจ (วันหมดอายุมาก่อนวันผลิตได้) หมวดหมู่ผิดก็รับไว้ | Medium |
| SMELL-06 | **Magic Numbers** | L147, 149, 151 (ขีดจำกัดอุณหภูมิ); L263 (`24`); L205 (`0.5`); L268 (`0.3`); L227 (`range(1, 6)`) | กฎธุรกิจซ่อนอยู่ในตัวเลขตรง ๆ | เปลี่ยนกฎ เช่น ชั่วโมงโทษ ต้องไล่หาทั่วโค้ด และผู้ดูแลคนใหม่ไม่รู้ความหมาย | Medium |
| SMELL-07 | **Duplicated Code** | ช่วงอุณหภูมิ L35–36, 49–50, 63–64, 77–78 เทียบกับ L146–151; ข้อความหัวเมนู L119–121, 182–184, 219–221 | ขีดจำกัดโซนเดียวกันเขียนไว้หลายที่ และไม่ตรงกันแล้ว (แซลมอน −22 °C แต่ inbound ใช้ −25 °C สำหรับ `FREEZER-Z1`) | ค่าขีดจำกัดค่อย ๆ ไม่ตรงกัน ล็อตในโซนเดียวกันใช้กฎต่างกัน | Medium |
| SMELL-08 | **Shotgun Surgery** | การเพิ่มโซนใหม่ต้องแก้ที่ L143, L146–151, L224, L231–241 | ความรู้เรื่องโซนกระจายอยู่ในข้อความถาม บล็อก if/else และตัวจำลองเซนเซอร์ | ลืมแก้บางจุดได้ง่าย จุดที่ลืมจะใช้ช่วงอุณหภูมิห้อง (L150–151) โดยไม่มีคำเตือน | Medium |
| SMELL-09 | **Repeated Switches** | `main_menu()` L312–328; `if/elif` ของโซน L146–151 และ L231–241 | ใช้ `if/elif` ต่อกันยาวเพื่อเทียบข้อความ | เพิ่มเมนูหรือโซนทีไรต้องต่อสายเงื่อนไขยาวขึ้น ขัดหลัก Open/Closed | Low |
| SMELL-10 | **Dead Code** | `global_system_logs` L18, `global_is_locked` L20, `global_sensors` ใน `init_system_data` L25; `base_expiry_date` L167 ถูกเขียนแต่ไม่เคยถูกอ่าน | ตัวแปรและฟิลด์ที่ไม่มีโค้ดใดใช้ | ทำให้ผู้อ่านเข้าใจผิดว่ามีระบบ log หรือ lock อยู่ และเสียเวลาตรวจโค้ด | Low |
| SMELL-11 | **Divergent Change** (ชั้นงานปนกัน) | `process_outbound_order()` L180–214; `process_inbound()` L117–178 | UI (`print`/`input`) ตรรกะธุรกิจ และการเก็บข้อมูลอยู่ในฟังก์ชันเดียว | แก้ UI แก้กฎ หรือแก้ที่เก็บข้อมูล ล้วนต้องแก้ฟังก์ชันเดียวกัน เสี่ยงเกิด regression สูง | High |
| SMELL-12 | **Comments** (ใช้คอมเมนต์กลบกลิ่น) | L5 `DO NOT TOUCH GLOBAL VARIABLES!`; L132, L202, L262 | คอมเมนต์เตือนปัญหาแทนที่จะแก้โค้ด | การดูแลรักษาเกิดจากความกลัว บั๊กที่รู้อยู่แล้วถูกจดไว้แต่ยังอยู่ในโค้ด | Low |

**รวม:** 12 รายการ (Critical 2, High 3, Medium 4, Low 3)

### แนวทางสำหรับสัปดาห์ที่ 4 เป็นต้นไป (ข้อมูลตั้งต้นของ EPIC-2)

1. เขียน Characterization Test (PyTest) ของเมนู 2, 3 และ 4 **ก่อน** Refactor (SMELL-01, 03)
2. แยก `Product` dataclass และตาราง `ZoneConfig` (SMELL-05, 06, 07, 08)
3. แยกชั้นงานเป็น `ui/`, `services/`, `repository/` พร้อม atomic file writing (SMELL-02, 04, 11)
4. ตรวจค่าจำนวนสินค้า และใส่ lock ครอบขั้นตอนตรวจแล้วตัดยอด (SMELL-03)