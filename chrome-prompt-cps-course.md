งาน: สร้างหลักสูตร CPS (อบรม 2 วัน: 22/12/2026 และ 23/12/2026) ในโปรแกรม CPS Survey โดยอัปเดตไฟล์ Training.gs หนึ่งไฟล์ แล้วรันฟังก์ชัน setupCpsCourse หนึ่งครั้ง

สิ่งที่ห้ามทำ:
- ห้ามแก้ไฟล์อื่นนอกจาก Training.gs (เช่น รหัส.gs / Code.gs, Tests.gs, Survey.html, Dashboard.html, Mascot.html, Helmet.html และไฟล์ .html อื่นๆ)
- ห้ามแตะ Project Settings → Script Properties (ADMIN_PASS)
- ห้าม Deploy และห้ามสร้าง New deployment (งานนี้เป็นการเพิ่มข้อมูลลงชีต ไม่ต้อง Deploy)
- ห้ามลบหรือแก้ข้อมูลในชีตใดๆ ด้วยมือ

ขั้นตอน:
1. เปิดแท็บใหม่ ไปที่ลิงก์นี้ แล้วคัดลอกข้อความทั้งหมด (ทั้งไฟล์ 447 บรรทัด ขึ้นต้นด้วย "// CPS Survey – home page" และจบด้วยฟังก์ชัน setupCpsCourse):
   https://raw.githubusercontent.com/changan-cps/CPS-Observation/claude/eager-heisenberg-qfa9mz/apps-script/Training.gs

2. เปิด Google Apps Script โปรเจกต์ "CPS Survey 2026" (script.google.com → My projects)
   ถ้าเจอข้อความเรื่องหลายบัญชี Google ให้ใช้บัญชีเจ้าของโปรเจกต์ หรือเติม ?authuser=0 / ?authuser=1 ท้ายลิงก์

3. ในรายการไฟล์ด้านซ้าย คลิกไฟล์ Training.gs
   - คลิกในตัวแก้โค้ด กด Ctrl+A แล้ววางข้อความจากข้อ 1 ทับทั้งหมด (Ctrl+V)
   - ตรวจว่าบรรทัดสุดท้ายของไฟล์เป็น "}" ของฟังก์ชัน setupCpsCourse และมีบรรทัด
     var CPS_COURSE_DAYS = ['2026-12-22', '2026-12-23'];
   - กดบันทึก (Ctrl+S หรือไอคอนแผ่นดิสก์) รอจนไม่มีจุดแสดงว่ายังไม่บันทึก

4. ที่แถบด้านบนของตัวแก้โค้ด เลือกชื่อฟังก์ชัน "setupCpsCourse" ในช่องเลือกฟังก์ชัน แล้วกดปุ่ม "Run" (เรียกใช้)
   - ถ้ามีหน้าขออนุญาต (Authorization required) ให้กด Review permissions → เลือกบัญชีเจ้าของโปรเจกต์ → Allow
     (ถ้าขึ้น "Google hasn't verified this app" ให้กด Advanced → Go to CPS Survey 2026 (unsafe) → Allow)
   - กด Run เพียงครั้งเดียว (ถ้ากดซ้ำก็ไม่เกิดหลักสูตรซ้ำ แต่ไม่จำเป็น)

5. ดู Execution log ด้านล่าง ต้องมีบรรทัด:
   Course CPS: pre-test 15 questions, post-test 30 questions, days 2026-12-22, 2026-12-23
   และ "Execution completed"
   ถ้ามี Error ให้คัดลอกข้อความ Error ทั้งหมดมารายงาน และหยุดทำงาน

6. ตรวจผลบนเว็บ (ดูอย่างเดียว ห้ามกดส่งแบบทดสอบ):
   - เปิด https://changan-cps.github.io/CPS-Observation/?page=home&v=train
     ต้องเห็นการ์ด "CPS (Changan Production System)" เพิ่มขึ้นในหลักสูตรอบรม
   - คลิกการ์ดนั้น ต้องเห็นรอบการอบรม 2 รอบ: 22/12/2026 และ 23/12/2026
   - คลิก "แบบทดสอบก่อนเรียน" ดูว่าขึ้นหน้าเลือกภาษา/รอบการอบรมได้ (ไม่ต้องทำต่อ)

7. รายงานกลับ: ผลจาก Execution log (ข้อ 5) และสิ่งที่เห็นในข้อ 6 (มีการ์ด CPS ไหม มีกี่รอบ วันที่อะไร)
