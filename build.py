# -*- coding: utf-8 -*-
# يولّد data.json من مجلدات الموقع + آخر فيديوهات قناة اليوتيوب (RSS)
# يُشغَّل تلقائياً عبر GitHub Action، ويمكن تشغيله محلياً: python build.py
import os, re, json, datetime, urllib.request
import xml.etree.ElementTree as ET

CHANNEL_ID = "UCi66WnTNfpYteCBGfhta0yg"
IMG = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")


def find_dir(name):
    """يجد المجلد مهما كانت حالة الأحرف (Ads / ads / ADS)"""
    for d in os.listdir("."):
        if os.path.isdir(d) and d.lower() == name.lower():
            return d
    print(f"⚠️ المجلد {name} غير موجود في جذر المستودع")
    return name


ADS_DIR, RES_DIR, ACT_DIR = find_dir("Ads"), find_dir("Res"), find_dir("Activities")


def read_text(path):
    # يدعم ملفات المفكرة بترميز UTF-8 أو الترميز العربي القديم (ANSI)
    for enc in ("utf-8-sig", "cp1256"):
        try:
            with open(path, encoding=enc) as f:
                return f.read().strip()
        except Exception:
            pass
    print("⚠️ تعذّرت قراءة", path)
    return ""


def numbered(folder, prefix, exts):
    """يجمع الملفات بصيغة prefix(xx).ext ويعيد {رقم: اسم الملف}"""
    out = {}
    if not os.path.isdir(folder):
        return out
    # يقبل: Ad(1).png  ad (1).PNG  Text(1).txt.txt (امتداد مكرر من ويندوز)
    pat = re.compile(r"^" + prefix + r"\s*\(\s*(\d+)\s*\)\s*((?:\.[A-Za-z0-9]+)+)$", re.I)
    for f in os.listdir(folder):
        m = pat.match(f.strip())
        if m and "." + m.group(2).lower().split(".")[-1] in exts:
            out[int(m.group(1))] = f
    return out


def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def build_ads():
    imgs = numbered(ADS_DIR, "ad", IMG)
    txts = numbered(ADS_DIR, "text", (".txt",))
    ads = []
    for n in sorted(set(imgs) | set(txts), reverse=True):  # تنازلي: الأحدث أولاً
        ads.append({
            "n": n,
            "img": f"{ADS_DIR}/{imgs[n]}" if n in imgs else "",
            "text": read_text(os.path.join(ADS_DIR, txts[n])) if n in txts else "",
        })
    return ads


def build_res():
    sections = []
    if not os.path.isdir(RES_DIR):
        return sections
    for d in sorted(os.listdir(RES_DIR), key=natural):
        p = os.path.join(RES_DIR, d)
        if not os.path.isdir(p):
            continue
        images = [f"{RES_DIR}/{d}/{f}" for f in sorted(os.listdir(p), key=natural)
                  if f.lower().endswith(IMG)]
        if images:
            sections.append({"name": d, "images": images})
    return sections


def build_activities():
    icons = numbered(ACT_DIR, "icon", IMG)
    urls = numbered(ACT_DIR, "url", (".txt",))
    acts = []
    for n in sorted(icons):
        lines = read_text(os.path.join(ACT_DIR, urls[n])).splitlines() if n in urls else []
        acts.append({
            "n": n,
            "icon": f"{ACT_DIR}/{icons[n]}",
            "url": lines[0].strip() if lines else "",
            "title": lines[1].strip() if len(lines) > 1 else "",  # السطر الثاني (اختياري) = اسم النشاط
        })
    return acts


def build_videos():
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=25).read())
        return [{
            "id": e.findtext("yt:videoId", "", ns),
            "title": e.findtext("a:title", "", ns),
            "date": e.findtext("a:published", "", ns),
        } for e in root.findall("a:entry", ns)]
    except Exception as ex:
        print("تعذّر جلب فيديوهات اليوتيوب:", ex)
        return []


if __name__ == "__main__":
    data = {
        "ads": build_ads(),
        "res": build_res(),
        "activities": build_activities(),
        "videos": build_videos(),
        "updated": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("الملفات الموجودة:")
    for d in (ADS_DIR, RES_DIR, ACT_DIR):
        if os.path.isdir(d):
            for root, _, files in os.walk(d):
                for f in files:
                    print("  ", os.path.join(root, f))
    print(f"ads={len(data['ads'])} res={len(data['res'])} "
          f"activities={len(data['activities'])} videos={len(data['videos'])}")
