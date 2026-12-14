# Claude Skills

Skill สำหรับ Claude Code แจกฟรี แยกตามสายงาน

## โครงสร้าง

```
<หมวด>/<ชื่อ skill>/SKILL.md
```

| หมวด | สำหรับงาน |
|---|---|
| [content](content/) | ทำคอนเทนต์: คลิป ภาพ บท เสียงพากย์ |

## ติดตั้ง skill ตัวเดียว

คัดลอกโฟลเดอร์ของ skill ไปไว้ที่ `~/.claude/skills/<ชื่อ skill>` แล้วทำตาม README ในโฟลเดอร์นั้น

```
git clone https://github.com/24GDUCK/claude-skills
cp -r claude-skills/content/talktou-news-reel ~/.claude/skills/
```

## คีย์และข้อมูลส่วนตัว

ทุก skill ในนี้ไม่มี API key มาให้ ผู้ใช้ต้องใส่คีย์ของตัวเองตาม README ของ skill นั้น

## ไลเซนส์

โค้ดใช้ MIT (ดู `LICENSE`) ส่วนฟอนต์และโมเดลที่แนบมาใช้ไลเซนส์ของเจ้าของเดิม ซึ่งอยู่ในโฟลเดอร์ของแต่ละ skill
