<div dir="rtl">

# HebVoice + KolAI-Nikud — הקראת עברית וניקוד אוטומטי על כרטיס מסך משלכם

> [!IMPORTANT]
> ## הקול שאתם שומעים הוא BlueTTS, של מקסים מליכוב
> **HebVoice אינו מודל דיבור חדש. כל הדיבור מופק על ידי [BlueTTS / BlueV3](https://github.com/maxmelichov/BlueTTS), שיצר [מקסים מליכוב](https://github.com/maxmelichov).**
> מודל הדיבור, הקולות המובנים ומודל ההגייה המקורי לעברית (RenikudPlus) הם פרי עבודתו. HebVoice רק אורז אותם כשרת מוכן להפעלה לטלפוניה בעברית. זהו פרויקט עצמאי ולא גרסה רשמית של BlueTTS.
>
> **[⭐ תנו כוכב ל-BlueTTS](https://github.com/maxmelichov/BlueTTS)** · **[לנסות באתר bluetts.com](https://bluetts.com)**

שרת הקראת עברית (TTS) וניקוד/פונמות (G2P) בקוד פתוח, מוכן לייצור:
- **מנוע דיבור**: [BlueV3 של BlueTTS](https://github.com/maxmelichov/BlueTTS), מאת מקסים מליכוב (רישיון MIT), עם הגדרות איכות משופרות (`16` צעדים, `cfg=3.5`, `pace=0.15`, אקולייזר בהירות, נירמול עוצמה).
- **מודל ניקוד מובנה**: [`kolai-he/KolAI-Nikud`](https://huggingface.co/kolai-he/KolAI-Nikud) (Apache-2.0), כוונון שלנו על בסיס [RenikudPlus](https://huggingface.co/notmax123/RenikudPlus) של מקסים מליכוב — אומן על טקסט עברי ציבורי **וגם על משפטי טלפוניה פרטיים (הנתונים אינם מפורסמים)**; מנצח את `RenikudPlus` ב-MILIM (`73.1%`) ומוריד בכ-רבע את שגיאות המילים של v9 בעברית של מערכות טלפוניה (`9.22%` מול `12.45%`), עם פשרה קטנה בסט המשפטים המוחזק (`gt.tsv WER 10.51%` מול `9.97%`).
- **12 תמהילי קולות** (כולל **Jonathan Pro**) שנוצרו מהקולות המובנים של BlueV3. הקולות המובנים מבוססים על דוברים ממאגר [LibriTTS-R](https://www.openslr.org/141/) (CC BY 4.0).
- **מהירות**: ~110 מילישניות למשפט על GPU (~פי 40 מזמן אמת), תמיכה ב-**WAV 44.1kHz** וב-**FLAC 8kHz** לטלפוניה (~46 KB למשפט).

---

## 1. לנסות בחינם תוך 2 דקות (Google Colab)
פתחו את [מחברת הניסיון החינמית ב-Colab](https://colab.research.google.com/github/showf68/hebvoice/blob/main/colab/HebVoice_demo.ipynb) ← בחרו **Runtime → Change runtime type → T4 GPU** ← לחצו **Runtime → Run all**.
כתבו כל משפט בעברית בלי ניקוד, בחרו קול מתוך הרשימה ושמעו מיד.

## 2. להריץ שרת משלכם בפקודה אחת (Docker + NVIDIA GPU)
מתאים לכל כרטיס מסך של NVIDIA עם לפחות 8GB VRAM (למשל RTX 3060 / 3090 / A4000 / L4):

</div>

```bash
docker run -d --name hebvoice --gpus all --restart unless-stopped \
  -p 8000:8000 \
  -e HEBVOICE_AUTH_TOKEN="$(openssl rand -hex 32)" \
  ghcr.io/showf68/hebvoice:latest
```

<div dir="rtl">

> **טיפ אבטחה**: בחשיפה לאינטרנט הציבורי, הוסיפו שכבת HTTPS (כגון Caddy, Nginx או Cloudflare Tunnel) לפני פורט 8000.

## 3. דוגמאות שימוש ב-API

</div>

```bash
# בדיקת תקינות (ציבורי)
curl -s http://localhost:8000/health

# רשימת כל הקולות הזמינים
curl -s http://localhost:8000/voices

# קבלת פונמות מדויקות בלבד (KolAI-Nikud)
curl -s -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"הלכתי לספר וקראתי ספר חדש ומרתק בזמן שחיכיתי."}' \
  http://localhost:8000/nikud

# יצירת קובץ שמע WAV איכותי
curl -s -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"שלום וברוכים הבאים למערכת ההודעות החדשה.","voice":"jonathan_pro_dp","format":"wav"}' \
  http://localhost:8000/tts -o hello.wav

# יצירת קובץ FLAC 8kHz חסכוני לטלפוניה
curl -s -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"להשארת הודעה הקישו אחת.","voice":"jonathan_pro_dp","format":"flac","sample_rate":8000}' \
  http://localhost:8000/tts -o menu.flac
```

<div dir="rtl">

## 4. שימוש ישיר ב-KolAI-Nikud בפייתון (החלפה ישירה של RenikudPlus)
המודל [`kolai-he/KolAI-Nikud`](https://huggingface.co/kolai-he/KolAI-Nikud) תואם 100% לממשק של `renikud_onnx.py` (כולל `speaker` / `target_speaker`) וזמין ב-**FP16** (619MB ל-GPU) וב-**INT8** (312MB ל-CPU):

</div>

```python
from huggingface_hub import hf_hub_download
from renikud_onnx import G2P

model_path = hf_hub_download("kolai-he/KolAI-Nikud", "kolai-nikud-v10c-fp16.onnx")
g2p = G2P(model_path)
print(g2p.phonemize("הלכתי לספר וקראתי ספר חדש ומרתק."))
```

<div dir="rtl">

## 5. קישורים נוספים
- **[BlueTTS, מודל הדיבור שעליו הכול בנוי](https://github.com/maxmelichov/BlueTTS)**
- [קרדיטים ורישיונות (`NOTICE.md`)](NOTICE.md)
- [פורטל מודלי ה-AI הפתוחים לעברית (STT · TTS · Nikud)](https://showf68.github.io/)
- [המדריך לסוכן בינה מלאכותית (`PROMPT_AGENT.md`)](PROMPT_AGENT.md)
- [מדידות ומבחנים מלאים (`BENCHMARKS.md`)](BENCHMARKS.md)

*גילוי נאות: קישורי Vast.ai בפרויקט עשויים לכלול קוד הפניה (`ref_id=622795`) ללא שום עלות נוספת עבורכם.*

</div>
