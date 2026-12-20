"""Offline, deterministic input methods; no document data is sent externally."""

PHONETIC = dict(zip("abcdefghijklmnopqrstuvwxyz", "ابچدفگحیجکلمنوپقرستعوزشےظ"))
# Explicit key mappings; uppercase exposes letters not present in the lowercase row.
PHONETIC.update({
    "a":"ا","b":"ب","c":"چ","d":"د","e":"ع","f":"ف","g":"گ","h":"ہ",
    "i":"ی","j":"ج","k":"ک","l":"ل","m":"م","n":"ن","o":"و","p":"پ",
    "q":"ق","r":"ر","s":"س","t":"ت","u":"ء","v":"ط","w":"و","x":"ش",
    "y":"ے","z":"ز","A":"آ","D":"ڈ","E":"ؑ","G":"غ","H":"ح","I":"ِ",
    "J":"ض","K":"خ","N":"ں","O":"ُ","R":"ڑ","S":"ص","T":"ٹ","U":"ئ",
    "W":"ؤ","X":"ژ","Y":"ؔ","Z":"ذ","C":"ث","V":"ظ","B":"بھ",
    "F":"ّ","L":"ؒ","M":"ؐ","P":"ْ",",":"،",";":"؛","?":"؟",".":"۔",
    "0":"۰","1":"۱","2":"۲","3":"۳","4":"۴","5":"۵","6":"۶","7":"۷","8":"۸","9":"۹",
})
ARABIC = {
    "q":"ض","w":"ص","e":"ث","r":"ق","t":"ف","y":"غ","u":"ع","i":"ه","o":"خ","p":"ح","[":"ج","]":"د",
    "a":"ش","s":"س","d":"ي","f":"ب","g":"ل","h":"ا","j":"ت","k":"ن","l":"م",";":"ك","'":"ط",
    "z":"ئ","x":"ء","c":"ؤ","v":"ر","b":"لا","n":"ى","m":"ة",",":"و",".":"ز","/":"ظ",
    "Q":"َ","W":"ً","E":"ُ","R":"ٌ","A":"ِ","S":"ٍ","G":"لأ","H":"أ","J":"ـ","N":"آ","B":"لآ","T":"لإ","Y":"إ","X":"ْ","?":"؟",
}
ROMAN = {
    "assalam":["السلام"], "alaikum":["علیکم"], "salam":["سلام"], "pakistan":["پاکستان"],
    "aap":["آپ"], "ap":["آپ"], "kaise":["کیسے"], "kesay":["کیسے"], "hain":["ہیں"],
    "hai":["ہے"], "mera":["میرا"], "meri":["میری"], "naam":["نام"], "atif":["عاطف"],
    "urdu":["اردو"], "zaban":["زبان"], "allah":["اللہ"], "hafiz":["حافظ"],
    "shukriya":["شکریہ"], "main":["میں"], "mein":["میں"], "hum":["ہم"],
    "kya":["کیا"], "ki":["کی"], "ka":["کا"], "ke":["کے"], "se":["سے"],
    "ko":["کو"], "aur":["اور"], "nahi":["نہیں"], "haan":["ہاں"], "theek":["ٹھیک"],
    "acha":["اچھا"], "bohat":["بہت"], "khush":["خوش"], "khushi":["خوشی"],
    "kitab":["کتاب"], "likhna":["لکھنا"], "parhna":["پڑھنا"], "dost":["دوست"],
    "waqt":["وقت"], "din":["دن"], "raat":["رات"], "ghar":["گھر"], "mein":["میں"],
    "yeh":["یہ"], "woh":["وہ"], "wo":["وہ"], "aaj":["آج"], "kal":["کل"],
    "subah":["صبح"], "mubarak":["مبارک"], "khuda":["خدا"], "dua":["دعا"],
    "duniya":["دنیا"], "mohabbat":["محبت"], "zindagi":["زندگی"], "talib":["طالب"],
    "ilm":["علم"], "school":["اسکول"], "shehar":["شہر"], "pani":["پانی"],
    "khana":["کھانا"], "dil":["دل"], "kaam":["کام"], "sach":["سچ"],
    "sath":["ساتھ"], "saath":["ساتھ"], "baat":["بات"], "kar":["کر"],
    "karo":["کرو"], "karta":["کرتا"], "karti":["کرتی"], "chahiye":["چاہیے"],
    "bhai":["بھائی"], "behen":["بہن"], "walid":["والد"], "walida":["والدہ"],
    "raza":["رضا"], "qalam":["قلم"], "kalam":["کلام","قلم"], "khair":["خیر"],
    "mujhe":["مجھے"], "tum":["تم"], "tera":["تیرا"], "aik":["ایک"], "ek":["ایک"],
    "do":["دو"], "teen":["تین"], "chaar":["چار"], "paanch":["پانچ"],
    "nexa":["نیکسا"], "sakta":["سکتا"], "sakti":["سکتی"], "liye":["لیے"],
    "liyeh":["لیے"], "apna":["اپنا"], "pyar":["پیار"], "mazmoon":["مضمون"],
}

def key_for(mode: str, text: str) -> str:
    return {"Urdu phonetic":PHONETIC, "Arabic":ARABIC}.get(mode, {}).get(text, text)

def candidates(word: str) -> list[str]:
    """Only known words are converted. Unknown Roman text is never guessed."""
    return ROMAN.get(word.casefold(), [])
