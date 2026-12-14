# Talktou News Reel

Skill สำหรับ Claude Code: ใส่หัวข้อ ได้คลิปเล่าเรื่องแนวตั้ง 1080x1920 พากย์ไทย

## ติดตั้ง

1. วางโฟลเดอร์นี้ที่ `~/.claude/skills/talktou-news-reel`
2. ติดตั้ง Python 3.10+, Google Chrome และ FFmpeg (`ffmpeg` กับ `ffprobe` ต้องอยู่ใน PATH)
3. รัน `pip install -r requirements.txt`

## ใส่คีย์ ElevenLabs ของตัวเอง

ชุดนี้ไม่มี API key มาให้ เลือกอย่างใดอย่างหนึ่ง

- ตั้งตัวแปรระบบ `ELEVENLABS_API_KEY`
- สร้างไฟล์ `credentials/elevenlabs.key` แล้ววางคีย์บรรทัดเดียว

แล้วใส่ voice_id ของเสียงที่เลือกในช่อง `"voice"` ของ `job.json` ค่าเสียงคิดจากบัญชี ElevenLabs ของคุณ
ก่อนส่งต่อโฟลเดอร์ ให้ลบ `credentials/` ออกทุกครั้ง

## ใช้งาน

สั่ง Claude ว่า "ทำคลิปหัวข้อ ..." หรือรันเอง

```
python tu.py new my-topic
python tu.py voice jobs/my-topic/job.json
python tu.py voice jobs/my-topic/job.json --yes
python tu.py render jobs/my-topic/job.json
```

คำสั่ง `voice` ที่ไม่มี `--yes` แค่นับตัวอักษร ไม่เสียเครดิต ผลงานอยู่ใน `output/`

ภาพ คลิป และเพลงที่นำมาใช้ ผู้ใช้ต้องตรวจสิทธิ์เอง

## ของที่แนบมา

- ฟอนต์ Kanit: SIL Open Font License (`fonts/OFL.txt`)
- โมเดลจับใบหน้า YuNet: MIT (`models/LICENSE`)
