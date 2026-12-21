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

def candidates(word: str, custom=None) -> list[str]:
    """Only known words are converted. Unknown Roman text is never guessed."""
    key=word.casefold()
    return list(dict.fromkeys(([custom[key]] if custom and key in custom else []) + ROMAN.get(key, [])))

# Common vocabulary for everyday prose and correspondence, with alternate spellings.
_EXTRA = """
aaya:آیا
aayi:آئی
aaye:آئے
ana:آنا
aana:آنا
jana:جانا
jaana:جانا
jao:جاؤ
jaaye:جائے
jaa:جا
gaya:گیا
gayi:گئی
gaye:گئے
raha:رہا
rahi:رہی
rahe:رہے
tha:تھا
thi:تھی
the:تھے
hoga:ہوگا
hogi:ہوگی
honge:ہوں گے
ho:ہو
hon:ہوں
hona:ہونا
hui:ہوئی
huwa:ہوا
hua:ہوا
hue:ہوئے
karna:کرنا
karein:کریں
karen:کریں
karenge:کریں گے
kiya:کیا
kiye:کیے
kaar:کار
kam:کم
zyada:زیادہ
ziada:زیادہ
sab:سب
kuch:کچھ
koi:کوئی
kon:کون
kaun:کون
kab:کب
kahan:کہاں
kahan:کہاں
kyun:کیوں
kyon:کیوں
kyunki:کیونکہ
agar:اگر
lekin:لیکن
magar:مگر
bhi:بھی
sirf:صرف
phir:پھر
ab:اب
abhi:ابھی
tak:تک
par:پر
per:پر
upar:اوپر
neeche:نیچے
andar:اندر
bahar:باہر
samne:سامنے
piche:پیچھے
peechay:پیچھے
pehle:پہلے
baad:بعد
bar:بار
baar:بار
har:ہر
hamara:ہمارا
hamari:ہماری
hamare:ہمارے
aapka:آپ کا
aapki:آپ کی
apka:آپ کا
apki:آپ کی
unka:ان کا
unki:ان کی
unke:ان کے
uska:اس کا
uski:اس کی
iske:اس کے
isko:اس کو
unko:ان کو
ham:ہم
tumhara:تمہارا
tumhari:تمہاری
tumhe:تمہیں
tumhein:تمہیں
mujh:مجھ
mujhay:مجھے
mujhy:مجھے
usay:اسے
isse:اس سے
unse:ان سے
unhen:انہیں
inhen:انہیں
woh:وہ
yahan:یہاں
wahan:وہاں
jidhar:جدھر
udhar:ادھر
idhar:ادھر
aisi:ایسی
aisa:ایسا
aise:ایسے
jaisa:جیسا
waisa:ویسا
itna:اتنا
itni:اتنی
itne:اتنے
kitna:کتنا
kitni:کتنی
kitne:کتنے
bura:برا
buri:بری
achhi:اچھی
achi:اچھی
achay:اچھے
achha:اچھا
behtar:بہتر
behtareen:بہترین
naya:نیا
nayi:نئی
purana:پرانا
purani:پرانی
bara:بڑا
bari:بڑی
chota:چھوٹا
choti:چھوٹی
lamba:لمبا
mushkil:مشکل
asaan:آسان
asani:آسانی
zaroor:ضرور
zaruri:ضروری
zaroori:ضروری
shayed:شاید
shayad:شاید
bilkul:بالکل
hamesha:ہمیشہ
aksar:اکثر
kabhi:کبھی
jaldi:جلدی
dheere:دھیرے
der:دیر
roz:روز
rozana:روزانہ
hafta:ہفتہ
mahina:مہینہ
saal:سال
salaam:سلام
assalaam:السلام
alikum:علیکم
walaikum:وعلیکم
waalaikum:وعلیکم
meherbani:مہربانی
mehrbani:مہربانی
maaf:معاف
maafi:معافی
khuda:خدا
inshallah:ان شاء اللہ
mashallah:ما شاء اللہ
alhamdulillah:الحمد للہ
bismillah:بسم اللہ
amin:آمین
ameen:آمین
janab:جناب
mohtaram:محترم
mohtarama:محترمہ
aziz:عزیز
sahib:صاحب
sahiba:صاحبہ
hazrat:حضرت
izzat:عزت
ehtram:احترام
adab:آداب
arz:عرض
darkhwast:درخواست
darkhast:درخواست
khat:خط
jawab:جواب
sawal:سوال
paigham:پیغام
khabar:خبر
akhbar:اخبار
tareekh:تاریخ
tarikh:تاریخ
mauzu:موضوع
mozoo:موضوع
unwan:عنوان
mazameen:مضامین
tehreer:تحریر
tahrir:تحریر
kahani:کہانی
nazm:نظم
sher:شعر
shayari:شاعری
adabi:ادبی
lafz:لفظ
alfaaz:الفاظ
jumla:جملہ
jumlay:جملے
safha:صفحہ
safhe:صفحے
kitaab:کتاب
kitaben:کتابیں
dars:درس
taleem:تعلیم
taaleem:تعلیم
ustad:استاد
talaba:طلبہ
madarsa:مدرسہ
jamiya:جامعہ
imtihan:امتحان
natija:نتیجہ
kamyabi:کامیابی
kamiyabi:کامیابی
mehnat:محنت
tajurba:تجربہ
maloomat:معلومات
misaal:مثال
masla:مسئلہ
hal:حل،حال
maloom:معلوم
samajh:سمجھ
samajhna:سمجھنا
seekhna:سیکھنا
seekh:سیکھ
parhai:پڑھائی
likh:لکھ
likho:لکھو
padho:پڑھو
parho:پڑھو
padhna:پڑھنا
dekhna:دیکھنا
dekho:دیکھو
sunna:سننا
suno:سنو
bolna:بولنا
bolo:بولو
kehna:کہنا
kaho:کہو
milna:ملنا
milo:ملو
lena:لینا
lo:لو
dena:دینا
do:دو،دے
de:دے
batao:بتاؤ
batana:بتانا
banana:بنانا
banao:بناؤ
rakhna:رکھنا
rakho:رکھو
chalo:چلو
chalna:چلنا
rukna:رکنا
ruko:رکو
soch:سوچ
sochna:سوچنا
yaad:یاد
bhool:بھول
pata:پتا
pasand:پسند
napasand:ناپسند
umeed:امید
ummid:امید
khayal:خیال
maqsad:مقصد
irada:ارادہ
faisla:فیصلہ
zarurat:ضرورت
madad:مدد
khidmat:خدمت
masroof:مصروف
fursat:فرصت
sehat:صحت
tabiyat:طبیعت
dawa:دوا
khushboo:خوشبو
gham:غم
dukh:دکھ
sukoon:سکون
aman:امن
safar:سفر
mulk:ملک
qaum:قوم
watan:وطن
shehr:شہر
gaon:گاؤں
gali:گلی
bazar:بازار
bazaar:بازار
dukan:دکان
daftar:دفتر
ghar:گھر
kamra:کمرہ
darwaza:دروازہ
khirki:کھڑکی
kursi:کرسی
mez:میز
roti:روٹی
chawal:چاول
chai:چائے
doodh:دودھ
sabzi:سبزی
phal:پھل
rang:رنگ
safed:سفید
kala:کالا
neela:نیلا
hara:ہرا
lal:لال
surkh:سرخ
qeemat:قیمت
paise:پیسے
paisay:پیسے
rupay:روپے
karobar:کاروبار
tijarat:تجارت
naukri:نوکری
rozgar:روزگار
mushwara:مشورہ
ijazat:اجازت
intezar:انتظار
intizar:انتظار
mulaqat:ملاقات
mulaqaat:ملاقات
rishta:رشتہ
rishtay:رشتے
khandan:خاندان
bacha:بچہ
bachay:بچے
bachi:بچی
maa:ماں
baap:باپ
beta:بیٹا
beti:بیٹی
dada:دادا
dadi:دادی
nana:نانا
nani:نانی
shohar:شوہر
biwi:بیوی
barish:بارش
baarish:بارش
mausam:موسم
dhoop:دھوپ
garmi:گرمی
sardi:سردی
hawa:ہوا
aasman:آسمان
zameen:زمین
suraj:سورج
chand:چاند
sitara:ستارہ
samandar:سمندر
darya:دریا
pahar:پہاڑ
pahaar:پہاڑ
bagh:باغ
darakhth:درخت
darakhT:درخت
darakht:درخت
gul:گل
gulab:گلاب
khubsurat:خوبصورت
khoobsurat:خوبصورت
haseen:حسین
naseeb:نصیب
qismat:قسمت
waqia:واقعہ
waqiya:واقعہ
haqiqat:حقیقت
haq:حق
insaf:انصاف
insaaf:انصاف
azadi:آزادی
amanat:امانت
dosti:دوستی
insan:انسان
insaan:انسان
insaniyat:انسانیت
shakhs:شخص
log:لوگ
awam:عوام
awaz:آواز
awaaz:آواز
hunar:ہنر
fun:فن
sanat:صنعت
zariya:ذریعہ
taraqqi:ترقی
technology:ٹیکنالوجی
computer:کمپیوٹر
internet:انٹرنیٹ
software:سافٹ ویئر
file:فائل
font:فونٹ
"""
for _line in _EXTRA.strip().splitlines():
    _key, _value = _line.split(":", 1)
    ROMAN.setdefault(_key.casefold(), _value.split("،"))
