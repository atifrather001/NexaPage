"""Offline Roman Urdu input and dictionary-based proofreading.

No document text is transmitted. The separate lexical resources and their
licenses are documented in assets/language/NOTICE.md.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
import gzip
import json
import math
from pathlib import Path
import re
import unicodedata

from .keyboard import ROMAN
from .context_model import ContextModel
from .translit import Transliterator

ASSETS = Path(__file__).parent / "assets" / "language"
LETTERS = r"\u0621-\u063a\u0641-\u064a\u066e-\u066f\u0671-\u06d3\u06d5\u06ee-\u06ef\u06fa-\u06fc"
MARKS = r"\u064b-\u065f\u0670\u200c\u200d"
URDU_TOKEN = re.compile(f"[{LETTERS}][{LETTERS}{MARKS}]*")
ROMAN_TOKEN = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")
ALPHABET = "اآبپتٹثجچحخدڈذرڑزژسشصضطظعغفقکگلمنںوہھءؤئیے"
_NORMALIZE = str.maketrans({"ي":"ی", "ى":"ی", "ك":"ک", "ه":"ہ", "ـ":"", "\u200c":"", "\u200d":""})
# Prefer only clear, common spelling corrections. Do not automatically apply
# these to existing prose; even dictionary suggestions require user consent.
CORRECTIONS = {
    "زروت":"ضرورت", "زرورت":"ضرورت", "ضروت":"ضرورت", "ضرورط":"ضرورت",
    "مسلہ":"مسئلہ", "مسئلا":"مسئلہ", "مسلہء":"مسئلہ", "زریعہ":"ذریعہ",
    "زریعه":"ذریعہ", "زریعا":"ذریعہ", "ذریعا":"ذریعہ",
    "شکریا":"شکریہ", "کیونکے":"کیونکہ", "کیونک":"کیونکہ",
    "الگوردم":"الگورتھم", "تجربا":"تجربہ", "تجربح":"تجربہ",
    "خاہش":"خواہش", "خوہش":"خواہش", "خوشبوں":"خوشبو",
    "خصورت":"خوبصورت", "خو بصورت":"خوبصورت",
    "بہترر":"بہتر", "تعلمی":"تعلیمی", "تعلمیم":"تعلیم",
    "معبات":"محبت", "محبتت":"محبت", "پاکیستان":"پاکستان",
    "پاکستانن":"پاکستان", "پبلکشن":"پبلیکیشن", "صحتت":"صحت",
    "درخاست":"درخواست", "مزہب":"مذہب", "معزرت":"معذرت",
    "مغفرتت":"مغفرت", "انشااللہ":"ان شاء اللہ", "انشاءاللہ":"ان شاء اللہ",
    "ماشااللہ":"ما شاء اللہ", "الحمدللہ":"الحمد للہ", "اسسلام":"السلام",
    "واسلام":"والسلام", "ماوسم":"موسم", "لکھناا":"لکھنا",
}
# Priority mappings for everyday Pakistani Urdu, with varied casual spellings.
EXTRA = {
    "assalamu":"السلام", "assalamo":"السلام", "asalam":"السلام", "asslam":"السلام",
    "alikum":"علیکم", "alaykum":"علیکم", "alaykom":"علیکم", "walaikum":"وعلیکم",
    "walikum":"وعلیکم", "walaykum":"وعلیکم", "waalaikum":"وعلیکم",
    "mein":"میں", "mai":"میں", "mayn":"میں", "men":"میں", "main":"میں",
    "hn":"ہیں", "he":"ہے", "hy":"ہے", "hen":"ہیں", "hein":"ہیں", "hyn":"ہیں",
    "hon":"ہوں", "hun":"ہوں", "hoon":"ہوں", "hu":"ہوں", "houn":"ہوں",
    "kia":"کیا", "kiya":"کیا", "kiaa":"کیا", "ky":"کے", "k":"کے",
    "kese":"کیسے", "kaisay":"کیسے", "kesay":"کیسے", "kaisy":"کیسے", "kaysay":"کیسے",
    "kaisi":"کیسی", "kesi":"کیسی", "kasy":"کیسے", "kesein":"کیسے",
    "nai":"نہیں", "nhi":"نہیں", "nhe":"نہیں", "nahi":"نہیں", "nahin":"نہیں",
    "nhein":"نہیں", "nhein":"نہیں", "nahy":"نہیں", "nahiin":"نہیں",
    "boht":"بہت", "bohot":"بہت", "bht":"بہت", "buhat":"بہت", "buhut":"بہت",
    "bhot":"بہت", "bahot":"بہت", "beht":"بہت", "bohat":"بہت",
    "thek":"ٹھیک", "thik":"ٹھیک", "thyk":"ٹھیک", "teek":"ٹھیک",
    "tak":"تک", "takk":"تک", "jabtak":"جب تک", "jabtek":"جب تک",
    "baksh":"بخش", "bakhsh":"بخش", "bakshna":"بخشنا", "bakhshna":"بخشنا",
    "bakshnaa":"بخشنا", "bakhshnaa":"بخشنا",
    "baksha":"بخشا", "bakhsha":"بخشا", "bakshi":"بخشی", "bakhshi":"بخشی",
    "bakshish":"بخشش", "bakhshish":"بخشش",
    "bakshdiya":"بخش دیا", "bakhshdiya":"بخش دیا",
    "abba":"ابا", "abbaa":"ابا",
    "achaa":"اچھا", "acha":"اچھا", "achha":"اچھا", "accha":"اچھا",
    "achay":"اچھے", "achhe":"اچھے", "achi":"اچھی", "acchi":"اچھی",
    "mjy":"مجھے", "mujay":"مجھے", "mujhe":"مجھے", "mujhy":"مجھے", "mujhay":"مجھے",
    "mujhey":"مجھے", "tumhain":"تمہیں", "tumhen":"تمہیں",
    "agr":"اگر", "phr":"پھر", "phir":"پھر", "or":"اور", "aur":"اور",
    "lkn":"لیکن", "lekin":"لیکن", "kyunke":"کیونکہ", "kyunkeh":"کیونکہ",
    "q":"کیوں", "kyu":"کیوں", "kyon":"کیوں", "kiun":"کیوں",
    "kr":"کر", "krna":"کرنا", "krta":"کرتا", "krti":"کرتی", "krte":"کرتے",
    "kren":"کریں", "karega":"کرے گا", "karunga":"کروں گا", "karungi":"کروں گی",
    "kro":"کرو", "krlo":"کر لو", "karlo":"کر لو", "krlia":"کر لیا",
    "chahye":"چاہیے", "chahie":"چاہیے", "chahiyye":"چاہیے", "chahiye":"چاہیے",
    "chaie":"چاہیے", "chahyeh":"چاہیے", "chahein":"چاہیں",
    "apko":"آپ کو", "aapko":"آپ کو", "aapse":"آپ سے", "apse":"آپ سے",
    "apne":"اپنے", "apni":"اپنی", "aapne":"آپ نے", "humne":"ہم نے",
    "hamne":"ہم نے", "unhone":"انہوں نے", "unhon":"انہوں", "inhon":"انہوں",
    "isliye":"اس لیے", "islie":"اس لیے", "leye":"لیے", "lie":"لیے",
    "kliye":"کے لیے", "keliye":"کے لیے", "kyliye":"کے لیے", "liye":"لیے",
    "kal":"کل", "mausam":"موسم", "mosam":"موسم", "mousam":"موسم", "saaf":"صاف",
    "saf":"صاف", "saafh":"صاف", "aj":"آج", "aaj":"آج", "aajkal":"آج کل",
    "kahan":"کہاں", "kha":"کھا", "khaana":"کھانا", "khaane":"کھانے",
    "kahaan":"کہاں", "kaha":"کہا", "khn":"کہاں", "kahaaan":"کہاں",
    "yahan":"یہاں", "yahaan":"یہاں", "wahan":"وہاں", "wahaan":"وہاں",
    "koi":"کوئی", "koyi":"کوئی", "kuch":"کچھ", "kch":"کچھ",
    "gya":"گیا", "gyi":"گئی", "gye":"گئے", "aayay":"آئے",
    "jaenge":"جائیں گے", "jayenge":"جائیں گے", "jaunga":"جاؤں گا",
    "ayega":"آئے گا", "aayega":"آئے گا", "aunga":"آؤں گا",
    "milenge":"ملیں گے", "milain":"ملیں", "likhen":"لکھیں",
    "likhain":"لکھیں", "likhye":"لکھیے", "likhiye":"لکھیے", "likhta":"لکھتا",
    "parhain":"پڑھیں", "parhen":"پڑھیں", "parhiye":"پڑھیے", "parhta":"پڑھتا",
    "shukria":"شکریہ", "shukriya":"شکریہ", "shukriah":"شکریہ",
    "khushamdeed":"خوش آمدید", "amdeed":"آمدید", "bakhair":"بخیر",
    "inshaallah":"ان شاء اللہ", "inshallah":"ان شاء اللہ", "insha":"ان شاء",
    "mashaallah":"ما شاء اللہ", "mashallah":"ما شاء اللہ", "alhamdulillah":"الحمد للہ",
    "bismillah":"بسم اللہ", "subhanallah":"سبحان اللہ", "jazakallah":"جزاک اللہ",
    "jazak":"جزاک", "alhamdulilah":"الحمد للہ", "rahmatullah":"رحمۃ اللہ",
    "mohammad":"محمد", "muhammad":"محمد", "muhammed":"محمد", "mohammed":"محمد",
    "ahmad":"احمد", "ahmed":"احمد", "ali":"علی", "umar":"عمر", "omar":"عمر",
    "ayesha":"عائشہ", "aisha":"عائشہ", "fatima":"فاطمہ", "ibrahim":"ابراہیم",
    "lahore":"لاہور", "karachi":"کراچی", "islamabad":"اسلام آباد",
    "peshawar":"پشاور", "quetta":"کوئٹہ", "kashmir":"کشمیر", "canada":"کینیڈا",
    "toronto":"ٹورنٹو", "brampton":"برامپٹن", "nexapage":"نیکسا پیج",
    "tehzeeb":"تہذیب", "tehqiq":"تحقیق", "tahqiq":"تحقیق", "tahqeeq":"تحقیق",
    "mausooq":"موثق", "mauzu":"موضوع", "mauzoo":"موضوع", "mozoo":"موضوع",
    "zariye":"ذریعے", "zaria":"ذریعہ", "zariya":"ذریعہ", "zaroorat":"ضرورت",
    "zarorat":"ضرورت", "zarurat":"ضرورت", "zaroor":"ضرور", "masla":"مسئلہ",
    "maslay":"مسائل", "masail":"مسائل", "moamla":"معاملہ", "mamla":"معاملہ",
    "muaamla":"معاملہ", "mohtaram":"محترم", "mohtarma":"محترمہ",
    "mohtarmah":"محترمہ", "darkhwast":"درخواست", "darkhast":"درخواست",
    "khwahish":"خواہش", "khwaish":"خواہش", "khawhish":"خواہش",
    "khobsurat":"خوبصورت", "khoobsurat":"خوبصورت", "khubsurat":"خوبصورت",
    "maazrat":"معذرت", "mazrat":"معذرت", "mukammal":"مکمل", "mukamal":"مکمل",
    "mukhtasar":"مختصر", "mufassal":"مفصل", "mufasal":"مفصل",
    "moashra":"معاشرہ", "muashra":"معاشرہ", "muashray":"معاشرے",
    "muashi":"معاشی", "maeeshat":"معیشت", "maishat":"معیشت",
    "siyasat":"سیاست", "siyasi":"سیاسی", "sahafat":"صحافت", "sahafi":"صحافی",
    "akhlaqi":"اخلاقی", "akhlaq":"اخلاق", "tehreek":"تحریک", "tehrik":"تحریک",
    "tarteeb":"ترتیب", "tarteb":"ترتیب", "tasveer":"تصویر", "tasvir":"تصویر",
    "tashreeh":"تشریح", "tashrih":"تشریح", "tafreeh":"تفریح",
    "tashkeel":"تشکیل", "tanzeem":"تنظیم", "tazkira":"تذکرہ",
    "tazkara":"تذکرہ", "tafseel":"تفصیل", "tafsil":"تفصیل", "tafseer":"تفسیر",
    "tafsir":"تفسیر", "tarjuma":"ترجمہ", "tarjumah":"ترجمہ",
    "nuskha":"نسخہ", "nuskhah":"نسخہ", "nashir":"ناشر", "ishaat":"اشاعت",
    "isha'at":"اشاعت", "matba":"مطبَع", "editor":"ایڈیٹر", "document":"ڈاکومنٹ",
    "keyboard":"کی بورڈ", "teacher":"ٹیچر", "student":"اسٹوڈنٹ",
    "welcome":"ویلکم", "congratulations":"کانگریچولیشنز", "hello":"ہیلو",
    "salam":"سلام", "salaam":"سلام", "slam":"سلام", "hal":"حال", "haal":"حال",
    "likhni":"لکھنی", "likhne":"لکھنے", "likhay":"لکھے", "likhe":"لکھے", "likhunga":"لکھوں گا",
    "parhni":"پڑھنی", "parhne":"پڑھنے", "parhay":"پڑھے", "padhni":"پڑھنی", "parhunga":"پڑھوں گا",
    "hifazat":"حفاظت", "hifaazat":"حفاظت", "hifazati":"حفاظتی", "zroorat":"ضرورت",
    "taleemi":"تعلیمی", "taaleemi":"تعلیمی", "talimi":"تعلیمی", "taleem":"تعلیم",
    "muhafiz":"محافظ", "muhafizat":"محافظت", "mukaalma":"مکالمہ", "mukalma":"مکالمہ",
    "khateeb":"خطیب", "tahreeri":"تحریری", "tehreeri":"تحریری", "tehreer":"تحریر",
    "mukhtalif":"مختلف", "mutalib":"مطالب", "mutaliq":"متعلق", "mutaaliq":"متعلق",
    "mutaala":"مطالعہ", "mutalea":"مطالعہ", "mutaale":"مطالعے", "mutaalaat":"مطالعات",
    "qawaid":"قواعد", "qawaaid":"قواعد", "qabil":"قابل", "qaabil":"قابل",
    "qabiliyat":"قابلیت", "qaabiliyat":"قابلیت", "imtiaz":"امتیاز",
    "ehtiyat":"احتیاط", "ihtiyat":"احتیاط", "ihtiyaat":"احتیاط",
    "muhim":"مہم", "aham":"اہم", "ehm":"اہم", "ahmiyat":"اہمیت",
    "ehmiyat":"اہمیت", "mumkin":"ممکن", "imkaan":"امکان",
    "khayalat":"خیالات", "khayalaat":"خیالات", "tasavvur":"تصور",
    "tasawwur":"تصور", "taassur":"تاثر", "tasdeeq":"تصدیق", "tasdiq":"تصدیق",
    "inayat":"عنایت", "inaayat":"عنایت", "hikmat":"حکمت", "hikmatamli":"حکمت عملی",
    "mohlat":"مہلت", "mauqa":"موقع", "moqa":"موقع", "mouqa":"موقع",
    "mauqay":"مواقع", "mawaqe":"مواقع", "mauqif":"موقف", "moqif":"موقف",
    "mukhalif":"مخالف", "mukhalifat":"مخالفت", "muwafiq":"موافق",
    "itibaari":"اعتباری", "aitbaar":"اعتبار", "aitemad":"اعتماد", "etimad":"اعتماد",
    "aitraaz":"اعتراض", "aitraz":"اعتراض", "ittefaq":"اتفاق", "ittifaq":"اتفاق",
    "ikhtilaf":"اختلاف", "ikhtilaaf":"اختلاف", "intikhab":"انتخاب",
    "intekhab":"انتخاب", "intikhaab":"انتخاب", "ijtema":"اجتماع", "ijtima":"اجتماع",
    "ijtemaai":"اجتماعی", "infiradi":"انفرادی", "ijlas":"اجلاس", "ijlaas":"اجلاس",
    "aelaniya":"اعلانیہ", "ailan":"اعلان", "elan":"اعلان", "elaniya":"اعلانیہ",
    "ihtimam":"اہتمام", "ehtimam":"اہتمام", "intizam":"انتظام", "intezam":"انتظام",
    "tarbiyat":"تربیت", "tajdeed":"تجدید", "tajziya":"تجزیہ", "tajzia":"تجزیہ",
    "jaiza":"جائزہ", "jaayza":"جائزہ", "taweel":"طویل", "taveel":"طویل",
    "mukhtalif":"مختلف", "mustaqbil":"مستقبل", "maazi":"ماضی", "mazi":"ماضی",
    "haalat":"حالات", "haalaat":"حالات", "madadgar":"مددگار",
    "taawun":"تعاون", "taavun":"تعاون", "taaluq":"تعلق", "taluq":"تعلق",
    "talauq":"تعلق", "taluqat":"تعلقات", "muntazim":"منتظم",
    "muntashir":"منتشر", "muntakhib":"منتخب", "munasib":"مناسب",
    "munaseb":"مناسب", "na munasib":"نامناسب", "naqal":"نقل",
    "naqsha":"نقشہ", "naqsh":"نقش", "naqshe":"نقشے",
    "mushahida":"مشاہدہ", "mushaahida":"مشاہدہ", "tajurba":"تجربہ",
    "tajriba":"تجربہ", "tajurbati":"تجرباتی", "tajarba":"تجربہ",
    "taqat":"طاقت", "taaqat":"طاقت", "salahiyat":"صلاحیت", "salaahiyat":"صلاحیت",
    "meeyar":"معیار", "mayar":"معیار", "miyaar":"معیار", "mayari":"معیاری",
    "nizam":"نظام", "nizaam":"نظام", "qanoon":"قانون", "qanooni":"قانونی",
    "hukumat":"حکومت", "hakoomat":"حکومت", "hukoomat":"حکومت",
    "zimmedari":"ذمہ داری", "zimadari":"ذمہ داری", "zimmadari":"ذمہ داری",
    "zimmedar":"ذمہ دار", "zimadar":"ذمہ دار",
    "saafai":"صفائی", "safai":"صفائی", "safayi":"صفائی",
    "khususi":"خصوصی", "khasoosi":"خصوصی", "khusoosi":"خصوصی",
    "amoomi":"عمومی", "umoomi":"عمومی", "aam":"عام", "aamtor":"عام طور",
    "tadbeer":"تدبیر", "tadbir":"تدبیر", "takmeel":"تکمیل", "takmil":"تکمیل",
    "mustaqil":"مستقل", "mustaqeel":"مستقل", "waazeh":"واضح", "wazeh":"واضح",
    "wazahat":"وضاحت", "wazaahat":"وضاحت", "wasee":"وسیع", "wusaat":"وسعت",
    "guzarish":"گزارش", "guzaarish":"گزارش", "izhar":"اظہار", "izhaar":"اظہار",
    "taaruf":"تعارف", "taruf":"تعارف", "taraki":"ترقی", "taraqqi":"ترقی",
    "tareef":"تعریف", "taareef":"تعریف", "tarif":"تعریف",
    "taraf":"طرف", "tarf":"طرف", "tarafain":"طرفین",
    # Common kinship terms, including Roman spellings that omit final heh.
    "khala":"خالہ", "khaala":"خالہ", "khalaa":"خالہ", "khaalaa":"خالہ",
    "khalah":"خالہ", "khaalah":"خالہ",
    "khalu":"خالو", "khaloo":"خالو", "khaalu":"خالو", "khaaloo":"خالو",
    "mamu":"ماموں", "mamoo":"ماموں", "maamu":"ماموں", "maamoo":"ماموں",
    "mami":"مامی", "maami":"مامی", "mamee":"مامی",
    "mumani":"ممانی", "mumaanee":"ممانی", "mumaani":"ممانی",
    "chachi":"چچی", "chachee":"چچی", "chachii":"چچی",
    "phuphi":"پھوپھی", "phoophi":"پھوپھی", "phoophee":"پھوپھی",
    "phuppi":"پھپھی", "phuppo":"پھپھو", "phoopho":"پھوپھو",
    "taya":"تایا", "taaya":"تایا", "tayee":"تائی", "taai":"تائی",
    "dada":"دادا", "daada":"دادا", "dadi":"دادی", "daadi":"دادی",
    "nana":"نانا", "naana":"نانا", "nani":"نانی", "naani":"نانی",
    "muasar":"مؤثر", "moassar":"مؤثر", "moassir":"مؤثر", "moasra":"معاشرہ",
    "asar":"اثر", "asraat":"اثرات", "masroofiyat":"مصروفیت",
    "musalsal":"مسلسل", "musalasal":"مسلسل", "mufeed":"مفید", "mufid":"مفید",
    "fawaid":"فوائد", "nuqsan":"نقصان", "nuksan":"نقصان",
    "faida":"فائدہ", "fayda":"فائدہ", "faaida":"فائدہ", "mehnati":"محنتی",
    "saabit":"ثابت", "sabit":"ثابت", "saboot":"ثبوت", "dalil":"دلیل",
    "daleel":"دلیل", "daera":"دائرہ", "daira":"دائرہ",
    "sahulat":"سہولت", "sahoolat":"سہولت", "sahulatein":"سہولتیں",
    "hidayat":"ہدایت", "hidaayat":"ہدایت", "rahnumai":"رہنمائی", "rehnumai":"رہنمائی",
    "rehnumayi":"رہنمائی", "rahnumayi":"رہنمائی",
    "mohtaj":"محتاج", "mohataj":"محتاج", "ghalati":"غلطی", "galti":"غلطی",
    "ghalti":"غلطی", "durust":"درست", "durusti":"درستی", "islaah":"اصلاح",
    "islah":"اصلاح", "imla":"املا", "lafzon":"لفظوں", "alfaaz":"الفاظ",
    "jumlon":"جملوں", "sarf":"صرف", "nahw":"نحو", "qiraat":"قرأت",
    "talafuz":"تلفظ", "talaffuz":"تلفظ", "qira'at":"قرأت",
    "urduon":"اردو", "urdu":"اردو", "zuban":"زبان", "zubaan":"زبان",
    "perha":"پڑھا", "perhna":"پڑھنا", "pura":"پورا", "pori":"پوری",
    "poonch":"پونچھ", "pochna":"پوچھنا", "poochna":"پوچھنا",
    "ne":"نے", "nay":"نے", "ney":"نے",
    "mainne":"میں نے", "meinay":"میں نے", "maine":"میں نے", "mainay":"میں نے", "menay":"میں نے", "mene":"میں نے", "hamain":"ہمیں", "hamein":"ہمیں",
    "hamen":"ہمیں", "humain":"ہمیں", "hummein":"ہم میں", "hamaray":"ہمارے",
    "unhain":"انہیں", "unhein":"انہیں", "inhain":"انہیں", "inhein":"انہیں",
    "usne":"اس نے", "isne":"اس نے", "usko":"اس کو", "usay":"اسے", "isse":"اس سے",
    "jaisay":"جیسے", "wesay":"ویسے", "waise":"ویسے", "vaise":"ویسے",
    "waisay":"ویسے", "jese":"جیسے", "jesay":"جیسے", "jis":"جس", "jo":"جو",
    "jinka":"جن کا", "jiski":"جس کی", "jiske":"جس کے", "jisse":"جس سے",
    "jab":"جب", "tab":"تب", "jabke":"جبکہ", "jabkay":"جبکہ",
    "joab":"جواب", "jawaab":"جواب", "jawabdehi":"جواب دہی",
    "zindgi":"زندگی", "zndagi":"زندگی", "zindagi":"زندگی",
    "btao":"بتاؤ", "bta":"بتا", "btana":"بتانا", "samjh":"سمجھ",
    "smjh":"سمجھ", "smjha":"سمجھا", "samjhna":"سمجھنا",
    "skti":"سکتی", "skta":"سکتا", "sktay":"سکتے", "sakte":"سکتے",
    "sken":"سکیں", "sakain":"سکیں", "sakein":"سکیں", "wala":"والا",
    "wali":"والی", "walay":"والے", "wale":"والے", "walon":"والوں",
    "poora":"پورا", "poori":"پوری", "poore":"پورے", "purey":"پورے",
    "thori":"تھوڑی", "thora":"تھوڑا", "thore":"تھوڑے", "thorey":"تھوڑے",
    "thoraa":"تھوڑا", "thoraay":"تھوڑے", "aadha":"آدھا", "aadhi":"آدھی",
    "saal":"سال", "mahinay":"مہینے", "mahine":"مہینے", "haftay":"ہفتے",
    "dino":"دنوں", "raton":"راتوں", "salon":"سالوں", "saalon":"سالوں",
    "kitabon":"کتابوں", "kitaabon":"کتابوں", "kitaabain":"کتابیں", "kitabain":"کتابیں",
    "bachon":"بچوں", "bachchon":"بچوں", "doston":"دوستوں", "logon":"لوگوں",
    "gharon":"گھروں", "shehron":"شہروں", "shehr":"شہر", "aankhon":"آنکھوں",
    "ankhon":"آنکھوں", "aawazon":"آوازوں", "baaton":"باتوں", "baten":"باتیں",
    "batein":"باتیں", "baaton":"باتوں", "sawalat":"سوالات", "sawaal":"سوال",
    "jawabaat":"جوابات", "jawabat":"جوابات", "khayalon":"خیالوں",
    "kaamyaabi":"کامیابی", "kaamyabi":"کامیابی", "kamyab":"کامیاب",
    "nakam":"ناکام", "nakaam":"ناکام", "nakami":"ناکامی", "nakaami":"ناکامی",
    "madni":"مدنی", "deeni":"دینی", "deen":"دین", "dini":"دینی",
    "ibadat":"عبادت", "ibaadat":"عبادت", "seerat":"سیرت", "sirah":"سیرت",
    "sunnat":"سنت", "hadees":"حدیث", "hadith":"حدیث", "ahadees":"احادیث",
    "fiqh":"فقہ", "aqeeda":"عقیدہ", "aqeedah":"عقیدہ", "iman":"ایمان",
    "imaan":"ایمان", "rehmat":"رحمت", "rahmat":"رحمت", "barkat":"برکت",
    # Everyday words whose spelling alone suggests a different Urdu word.
    "ammi":"امی", "sabaq":"سبق", "iqbal":"اقبال", "khet":"کھیت", "kheton":"کھیتوں",
    "shair":"شاعر", "shayar":"شاعر", "shaair":"شاعر", "station":"اسٹیشن",
    "hathi":"ہاتھی", "haathi":"ہاتھی", "chirya":"چڑیا", "chiriya":"چڑیا", "peer":"پیر",
    "juma":"جمعہ", "jumma":"جمعہ", "itwar":"اتوار", "patla":"پتلا", "patli":"پتلی",
    "karwa":"کڑوا", "karwi":"کڑوی", "jhooth":"جھوٹ", "jhoota":"جھوٹا", "kaan":"کان",
    "muh":"منہ", "moonh":"منہ", "ghazal":"غزل", "ghazlen":"غزلیں", "gana":"گانا", "gaana":"گانا",
    "rupees":"روپے", "rupay":"روپے", "dar":"ڈر", "darr":"ڈر", "sabr":"صبر",
    "urna":"اڑنا", "urr":"اڑ", "bhagna":"بھاگنا", "pheinkna":"پھینکنا", "piya":"پیا",
    "website":"ویب سائٹ", "email":"ای میل", "faisalabad":"فیصل آباد", "sindh":"سندھ",
    "dehli":"دہلی", "delhi":"دہلی", "faiz":"فیض", "tohfa":"تحفہ", "tuhfa":"تحفہ", "tohfay":"تحفے",
    "amma":"اماں", "ammaan":"اماں", "azam":"اعظم", "khitab":"خطاب", "khitaab":"خطاب",
    "khareeda":"خریدا", "khareedi":"خریدی", "khareeday":"خریدے", "o":"و",
    "barakat":"برکت", "niyaz":"نیاز", "neeyat":"نیت", "niyat":"نیت",
    "sawab":"ثواب", "savaab":"ثواب", "gunah":"گناہ", "gunaah":"گناہ",
    "tauba":"توبہ", "toba":"توبہ", "tawba":"توبہ", "astaghfirullah":"استغفر اللہ",
    "rasool":"رسول", "rasul":"رسول", "nabi":"نبی", "anbiya":"انبیاء",
    "sahaba":"صحابہ", "sahabi":"صحابی", "allahumma":"اللہم", "jannat":"جنت",
    "jahannam":"جہنم", "duaen":"دعائیں", "duain":"دعائیں", "duaon":"دعاؤں",

}

# Irregular verb forms and common future particles cannot be inferred by
# merely removing vowels. Keep these explicit and distinct from feminine -i.
INFLECTED = {
    "rahay":"رہے", "rahey":"رہے", "rehay":"رہے", "rehey":"رہے",
    "rahe":"رہے", "rehe":"رہے", "raha":"رہا", "rahi":"رہی",
    "rehain":"رہیں", "rehein":"رہیں", "rahain":"رہیں", "rahein":"رہیں",
    "tha":"تھا", "thi":"تھی", "the":"تھے", "thay":"تھے", "they":"تھے",
    "ga":"گا", "gi":"گی", "ge":"گے", "gay":"گے", "gey":"گے",
    "gaye":"گئے", "gayi":"گئی", "gai":"گئی",
    "rahega":"رہے گا", "rahayga":"رہے گا", "raheyga":"رہے گا",
    "rahegi":"رہے گی", "rahaygi":"رہے گی",
    "rahenge":"رہیں گے", "rahaingay":"رہیں گے",
    "aaonga":"آؤں گا", "aonga":"آؤں گا", "aaunga":"آؤں گا", "aunga":"آؤں گا",
    "aaongi":"آؤں گی", "aongi":"آؤں گی", "aaungi":"آؤں گی", "aungi":"آؤں گی",
    "aaye":"آئے", "aayen":"آئیں", "aain":"آئیں", "aayein":"آئیں",
    "ayein":"آئیں", "ayen":"آئیں", "aayain":"آئیں",
    "jaaye":"جائے", "jaye":"جائے", "jaayen":"جائیں", "jayen":"جائیں",
    "jaein":"جائیں", "jaayein":"جائیں", "jaain":"جائیں",
    "jaao":"جاؤ", "jao":"جاؤ", "aao":"آؤ", "ao":"آؤ",
    "jaon":"جاؤں", "jaaon":"جاؤں", "jaaonga":"جاؤں گا", "jaonga":"جاؤں گا",
    "jaaungi":"جاؤں گی", "jaungi":"جاؤں گی", "jaongi":"جاؤں گی",
    "khaaye":"کھائے", "khaye":"کھائے", "khayen":"کھائیں", "khayein":"کھائیں",
    "khaain":"کھائیں", "khaaonga":"کھاؤں گا", "khaunga":"کھاؤں گا",
    "kiye":"کیے", "kiyay":"کیے", "kiyeh":"کیے",
    "diye":"دیے", "diyay":"دیے", "liye":"لیے", "liyay":"لیے",
    "dein":"دیں", "dain":"دیں", "lein":"لیں", "lain":"لیں",
    "dengay":"دیں گے", "denge":"دیں گے", "lengay":"لیں گے", "lenge":"لیں گے",
    "hoon":"ہوں", "hon":"ہوں", "honge":"ہوں گے", "hongay":"ہوں گے",
    "hogi":"ہوگی", "hoge":"ہوگے", "hogay":"ہوگے",
    "hojaye":"ہو جائے", "hojayega":"ہو جائے گا",
    "milain":"ملیں", "milein":"ملیں", "milen":"ملیں", "milayn":"ملیں",
    "milengay":"ملیں گے", "milenge":"ملیں گے",
    "parhney":"پڑھنے", "padhney":"پڑھنے",
    "chacha":"چچا", "chachaa":"چچا", "mohbat":"محبت", "smjhna":"سمجھنا", "koshish":"کوشش", "koshishain":"کوششیں", "mushkilat":"مشکلات",
    "khairiyat":"خیریت", "kheriyat":"خیریت", "subha":"صبح",
    "jitna":"جتنا", "jitni":"جتنی", "jitne":"جتنے",
    "utna":"اتنا", "utni":"اتنی", "utne":"اتنے",
    "itne":"اتنے", "kitne":"کتنے",
    "rahengi":"رہیں گی", "rehengi":"رہیں گی", "rahaingi":"رہیں گی",
    "aayenge":"آئیں گے", "ayenge":"آئیں گے", "aayengay":"آئیں گے",
    "aayengi":"آئیں گی", "ayengi":"آئیں گی",
    "jayengi":"جائیں گی", "jaayengi":"جائیں گی",
    "karengay":"کریں گے", "karenge":"کریں گے",
}

# Reviewed verb families. Only these actual infinitives may produce forms:
# Urdu nouns/adjectives ending in نا (e.g. اپنا, نانا, پرانا) must not be
# treated as verbs. Multiple Roman spellings of a root share its Urdu forms.
VERB_ROOTS = {
    "لکھنا", "پڑھنا", "کھانا", "آنا", "جانا", "ہونا", "کرنا", "سمجھنا",
    "سیکھنا", "دیکھنا", "سننا", "بولنا", "کہنا", "ملنا", "لینا", "دینا",
    "بتانا", "بنانا", "رکھنا", "چلنا", "رکنا", "سوچنا", "رہنا", "پینا",
    "سونا", "اٹھنا", "بیٹھنا", "جاننا", "چاہنا", "پوچھنا", "سکھانا",
    "خریدنا", "بیچنا", "کھولنا", "بندھنا", "سکنا", "آزمانا",
    "بھیجنا", "پہنچنا", "گزرنا", "گزارنا", "لگنا", "لگانا",
    "دوڑنا", "ہنسنا", "رونا", "کھیلنا", "جیتنا", "ہارنا", "ڈھونڈنا",
    "ڈالنا", "نکالنا", "نکلنا", "پہننا", "پکانا", "پکڑنا", "چھوڑنا",
    "ماننا", "بھولنا", "یاد رکھنا", "بچنا", "بچانا", "اتارنا", "اترنا",
    "چڑھنا", "چڑھانا", "سنبھالنا", "سجانا", "دھونا", "صاف کرنا",
    "پھینکنا", "توڑنا", "جوڑنا", "بدلنا", "بڑھنا", "بڑھانا", "گھٹنا",
    "کم کرنا", "لوٹنا", "لوٹانا", "بلانا", "چلانا", "بجھانا", "جلنا",
    "جلانا", "کھلنا", "پھیلانا", "پھیلنا", "مانگنا", "کمانا",
    "باندھنا", "لڑنا", "مرنا", "جینا", "بھرنا", "سہنا", "جھکنا", "چننا", "بخشنا",
}

# Additional common verbs missing from the inherited vocabulary.
VERB_SPELLINGS = {
    "bhejna":"بھیجنا", "pohanchna":"پہنچنا", "pahunchna":"پہنچنا",
    "pohnchna":"پہنچنا", "guzarna":"گزرنا",
    "guzarnaa":"گزرنا", "guzaarna":"گزارنا", "lagna":"لگنا", "lagana":"لگانا",
    "dorna":"دوڑنا", "daurna":"دوڑنا", "hansna":"ہنسنا", "ronaa":"رونا",
    "rona":"رونا", "khelna":"کھیلنا", "jeetna":"جیتنا",
    "haarna":"ہارنا", "dhoondna":"ڈھونڈنا", "dhundna":"ڈھونڈنا",
    "dalna":"ڈالنا", "daalna":"ڈالنا", "nikalna":"نکلنا", "nikaalna":"نکالنا",
    "pehenna":"پہننا", "pahenna":"پہننا", "pakana":"پکانا",
    "pakarna":"پکڑنا", "pakadna":"پکڑنا", "chorna":"چھوڑنا", "chhorna":"چھوڑنا",
    "chhodna":"چھوڑنا", "maanna":"ماننا", "bhoolna":"بھولنا", "bachna":"بچنا",
    "bachana":"بچانا", "utarna":"اترنا", "utarnaa":"اترنا", "utaarna":"اتارنا",
    "charhna":"چڑھنا", "chadhna":"چڑھنا", "charhana":"چڑھانا",
    "sambhalna":"سنبھالنا", "sanbhalna":"سنبھالنا", "sajana":"سجانا",
    "dhona":"دھونا", "phenkna":"پھینکنا", "torna":"توڑنا", "todna":"توڑنا",
    "jorna":"جوڑنا", "jodna":"جوڑنا", "badalna":"بدلنا", "barhna":"بڑھنا",
    "badhna":"بڑھنا", "barhana":"بڑھانا", "ghatna":"گھٹنا", "lautna":"لوٹنا",
    "lotna":"لوٹنا", "lautana":"لوٹانا", "bulana":"بلانا", "chalana":"چلانا",
    "bujhana":"بجھانا", "jalna":"جلنا", "jalana":"جلانا", "khilna":"کھلنا",
    "phailana":"پھیلانا", "phelana":"پھیلانا", "phailna":"پھیلنا",
    "mangna":"مانگنا", "maangna":"مانگنا", "kamana":"کمانا", "baandhna":"باندھنا",
    "larna":"لڑنا", "ladna":"لڑنا", "marna":"مرنا", "jeena":"جینا",
    "bharna":"بھرنا", "sehna":"سہنا", "jhukna":"جھکنا", "chunna":"چننا",
    "azmana":"آزمانا", "aazmana":"آزمانا", "sakna":"سکنا",
}

# Common informal first-person spellings, with the nasal verb separate
# from گا/گی as well as joined spellings (ayong ga, ayonga, ayongi).
# The final g in these specific shortened forms is not a second گا.
NASAL_FAMILIES = (
    ("آؤں", ("aon", "aaon", "aoun", "aaoun", "aoon", "aaoon", "aun", "aaun",
             "ayon", "aayon", "ayoun", "aayoun", "ayoon", "aayoon")),
    ("جاؤں", ("jaon", "jaaon", "jaoun", "jaaoun", "jaoon", "jaaoon", "jaun", "jaaun",
               "jayon", "jaayon", "jayoon", "jaayoon")),
    ("کھاؤں", ("khaon", "khaaon", "khaoun", "khaaoun", "khaoon", "khaaoon",
                "khaun", "khaaun", "khayon", "khaayon", "khayoon")),
    ("پیوں", ("piyoon", "piyun", "piyon", "peeyoon", "peeyon")),
    ("دوں", ("doon", "doun")),
    ("لوں", ("loon", "loun")),
)
for _urdu, _spellings in NASAL_FAMILIES:
    for _roman in _spellings:
        INFLECTED.setdefault(_roman, _urdu)
        INFLECTED.setdefault(_roman + "ga", _urdu + " گا")
        INFLECTED.setdefault(_roman + "gi", _urdu + " گی")
# Treat these familiar clipped forms as the verb, not as a whole future
# phrase; the user may already have typed a separate گا or گی.
INFLECTED.update({k:"آؤں" for k in ("ayong", "aayong", "aong", "aaong", "ayoung", "aayoung")})
INFLECTED.update({k:"جاؤں" for k in ("jaong", "jaaong", "jayong", "jaayong")})
INFLECTED.update({"aayonga":"آؤں گا", "ayonga":"آؤں گا", "aayongi":"آؤں گی",
                  "ayongi":"آؤں گی", "aayoungga":"آؤں گا", "aayounggi":"آؤں گی",
                  "ayoungga":"آؤں گا", "ayounggi":"آؤں گی"})

def normalise_urdu(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_NORMALIZE)
    return re.sub(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]", "", text)

CORRECTIONS = {normalise_urdu(k):v for k,v in CORRECTIONS.items()}

def normalise_roman(text: str) -> str:
    return text.casefold().replace("’","'").strip()

# Broad phonetic families. Distinguish digraphs (kh, gh, sh, ch) while
# treating short/long vowels and letters with the same Urdu sound flexibly.
_RMAP = {"آ":"a","ا":"a","ب":"b","پ":"p","ت":"t","ٹ":"t","ث":"s","ج":"j","چ":"ch",
         "ح":"h","خ":"kh","د":"d","ڈ":"d","ذ":"z","ر":"r","ڑ":"r","ز":"z","ژ":"zh",
         "س":"s","ش":"sh","ص":"s","ض":"z","ط":"t","ظ":"z","ع":"a","غ":"gh",
         "ف":"f","ق":"q","ک":"k","گ":"g","ل":"l","م":"m","ن":"n","ں":"n",
         "و":"o","ہ":"h","ھ":"h","ء":"","ؤ":"o","ئ":"i","ی":"i","ے":"e"}
def roman_shape(s: str) -> str:
    s=normalise_roman(s).replace("ph","f").replace("q","k").replace("w","o").replace("v","o").replace("y","i")
    s=re.sub(r"([a-z])\1+",r"\1",s)
    return s

def skeleton(s: str) -> str:
    return re.sub("[aeiou']","",roman_shape(s))

_ROMAN_TABLE=str.maketrans(_RMAP)

def romanised(word: str) -> str:
    return word.translate(_ROMAN_TABLE)

def deletions(word):
    return {word[:i]+word[i+1:] for i in range(len(word))}

def edit_distance(a: str, b: str) -> int:
    """Optimal string alignment distance including adjacent transposition."""
    prev2 = None
    prev = list(range(len(b)+1))
    for i, x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):
            v=min(prev[j]+1,row[-1]+1,prev[j-1]+(x!=y))
            if prev2 is not None and j>1 and x==b[j-2] and a[i-2]==y:
                v=min(v,prev2[j-2]+1)
            row.append(v)
        prev2,prev=prev,row
    return prev[-1]

@dataclass(frozen=True)
class RomanResult:
    choices: tuple[str,...]
    automatic: bool
    source: str
    # True when the first choice is a real Urdu word that fits the spelling
    # well enough for "convert every word" typing.
    confident: bool = False
    scores: tuple[float,...] = ()

def ending_variants(key: str, value: str):
    """Alternate renderings of the *same* Urdu suffix, not a global y/i swap."""
    groups = ()
    if value.endswith("یں"):
        groups = ("ein", "ain", "ayn", "en")
    elif value.endswith("ے"):
        groups = ("ay", "ey", "e")
    for ending in groups:
        if key.endswith(ending) and len(key) > len(ending):
            root = key[:-len(ending)]
            yield from (root + variant for variant in groups)
            return


@lru_cache(maxsize=4)
def curated_vocabulary(directory=ASSETS):
    directory = Path(directory)
    source = json.loads((directory / "nasikh_urdu.json").read_text(encoding="utf-8"))
    roman = {key:list(values) for key, values in ROMAN.items()}
    for key, values in source["words"].items():
        roman[key] = list(dict.fromkeys(values + roman.get(key, [])))
    for key, value in EXTRA.items():
        roman[key] = list(dict.fromkeys([value] + roman.get(key, [])))
    for key, value in {"jano":"جانو", "maslay":"مسئلے", "matba":"مطبَع", **INFLECTED}.items():
        roman[key] = list(dict.fromkeys([value] + roman.get(key, [])))
    for key, value in VERB_SPELLINGS.items():
        roman.setdefault(key, [value])
    generated = defaultdict(set)
    for key, values in roman.items():
        value = values[0]
        for variant in ending_variants(key, value):
            generated[variant].add(value)
        if value not in VERB_ROOTS or not key.endswith(("na", "naa")):
            continue
        stem = re.sub(r"naa?$", "", key)
        urdu = value[:-2]
        # Infinitive oblique/feminine and habitual participles.
        for suffixes, urdu_suffix in (
            (("ne", "nay", "ney"), "نے"),
            (("ni", "nee"), "نی"),
            (("ta", "taa"), "تا"),
            (("ti", "tee"), "تی"),
            (("te", "tay", "tey"), "تے"),
        ):
            for suffix in suffixes:
                generated[stem + suffix].add(urdu + urdu_suffix)
        # Consonant-final verb roots have regular subjunctive and future
        # forms; vowel-final roots (آنا, لینا, کھانا etc.) need irregular
        # treatment, so don't generate invalid forms for them.
        if urdu[-1] not in "اآیئےؤو":
            for suffix in ("e", "ay", "ey"):
                generated[stem + suffix].add(urdu + "ے")
                generated[stem + suffix + "ga"].add(urdu + "ے گا")
                generated[stem + suffix + "gi"].add(urdu + "ے گی")
            for suffix in ("en", "ein", "ain", "ayn"):
                generated[stem + suffix].add(urdu + "یں")
                for future in ("ge", "gay", "gey"):
                    generated[stem + suffix + future].add(urdu + "یں گے")
                generated[stem + suffix + "gi"].add(urdu + "یں گی")
            for suffix in ("un", "oon", "oun", "on"):
                generated[stem + suffix].add(urdu + "وں")
                generated[stem + suffix + "ga"].add(urdu + "وں گا")
                generated[stem + suffix + "gi"].add(urdu + "وں گی")
    inflections = {}
    for key, values in generated.items():
        if key not in roman:
            inflections[key] = tuple(sorted(values))
            if len(values) == 1:
                roman[key] = list(values)
    return roman, inflections


# Informal short spellings can represent distinct meanings. Keep these
# explicit and non-automatic: the user can choose the intended word.
AMBIGUOUS_ROMAN = {
    "taref": ("تعریف", "طرف", "تعارف"),
    "naye": ("نئے", "نے"),
    "tek": ("تک", "ٹھیک", "ٹیک"),
    "sher": ("شیر", "شعر"),
    "aam": ("عام", "آم"),
    "hal": ("حل", "حال", "ہل"),
    "haal": ("حال", "ہال"),
    "per": ("پر", "پیر", "پڑ"),
    "aman": ("امن", "امان"),
    "baray": ("بڑے", "بارے"),
    "daal": ("دال", "ڈال"),
    "bahar": ("باہر", "بہار"),
}
# These extremely common grammatical forms retain the trusted default
# automatically, but permit a contextual alternative for conjunctions.
CONTEXT_ALTERNATES = {
    "ke": ("کے", "کہ"),
    "kay": ("کے", "کہ"),
    "k": ("کے", "کہ"),
}
CONTEXT_SENSITIVE = frozenset(AMBIGUOUS_ROMAN) | frozenset(CONTEXT_ALTERNATES)


def starter_lookup(word, custom=None):
    """Same curated inflections even while the larger dictionary is loading."""
    key = normalise_roman(word)
    if custom and key in custom and custom[key]:
        return RomanResult((custom[key],), True, "Personal dictionary")
    if key in AMBIGUOUS_ROMAN:
        return RomanResult(AMBIGUOUS_ROMAN[key], False, "Spelling variants")
    roman, generated = curated_vocabulary()
    if key in roman:
        return RomanResult(tuple(roman[key][:6]), True, "Dictionary")
    if key in generated:
        return RomanResult(generated[key][:6], False, "Inflection variants")
    return RomanResult((), False, "Dictionary loading")


# Set phrases that read differently from their separate words:
# (Urdu already written, Roman word now typed) -> whole phrase.
_SALAM=("alaikum","alaykum","alikum","alaikom","aleikum","alaykom")
PHRASES={
    **{(before,word):"السلام علیکم" for before in ("السلام وہ","السلام و","السلام") for word in _SALAM},
    **{("وعلیکم",word):"وعلیکم السلام" for word in ("assalam","asalam","salam","salaam","assalaam")},
    **{("کتب",word):"کتب خانہ" for word in ("khana","khaana")},
    **{(before,word):"براہ کرم" for before in ("بارہ","برا","براہ") for word in ("karam","karm")},
    **{(before,word):"براہ مہربانی" for before in ("بارہ","برا","براہ") for word in ("meharbani","mehrbani","mehrabani")},
}

def phrase_reading(word,before):
    """Return (Urdu text to replace just before the word, phrase) or None."""
    key=normalise_roman(word)
    if key=="e":
        # A lone "e" after a noun is an izafat: "wazir e azam".
        noun=re.search(r"("+URDU_TOKEN.pattern+r") $",before)
        return (noun.group(),add_izafat(noun.group(1))) if noun else None
    for (lead,roman),value in PHRASES.items():
        if key==roman and re.search(r"(?:^|[^"+LETTERS+MARKS+r"])"+lead+r" $",before):
            return lead+" ",value
    return None

IZAFAT=re.compile(r"(?<![A-Za-z0-9@./-])([A-Za-z]+)-(e|i|o)-([A-Za-z]+)(?![A-Za-z0-9@/-])")

def add_izafat(word):
    """Join a noun to the next one (تاریخِ پاکستان), by its last letter."""
    if word.endswith("ہ") and not word.endswith("اہ"):return word[:-1]+"ۂ"
    if word.endswith(("ا","و")):return word+"ئے"
    return word+"\u0650"

_REKHTA=re.compile(r"ñ|\.[DT]|KH[a-z]|[a-z]KH|\b[DTG][a-z]*[a-z]\.[a-z]")
def plain_roman(text):
    """Turn Rekhta's scholarly spelling into the everyday Roman spelling.

    Only text that carries its distinctive signs (ñ, .D, KH) is touched.
    """
    if not _REKHTA.search(text):return text
    text=re.sub(r"\.D(h?)",r"r\1",text)
    text=text.replace("ñ","n").replace("KH","kh")
    return re.sub(r"(?<=[a-z])\.(?=[a-z])","",text)

# Preserve sentence and script boundaries. Neighbouring Roman words are only
# used as context if the trusted starter/personal dictionary can read them.
_CONTEXT_TOKEN = re.compile(r"(?P<urdu>"+URDU_TOKEN.pattern+r")|(?P<roman>"+ROMAN_TOKEN.pattern+r")|(?P<other>[^\s]|[\r\n\u2028\u2029])")

def context_words(text,custom=None,*,left=True):
    segment=text[-500:] if left else text[:500]
    matches=list(_CONTEXT_TOKEN.finditer(segment))
    tokens=[]
    for match in reversed(matches) if left else matches:
        if match.lastgroup=="other":break
        if match.lastgroup=="urdu":
            words=[normalise_urdu(match.group())]
        else:
            result=starter_lookup(match.group(),custom)
            if not result.automatic or not result.choices:break
            words=URDU_TOKEN.findall(normalise_urdu(result.choices[0]))
            if not words:break
        tokens.extend(reversed(words) if left else words)
        if len(tokens)>=2:break
    tokens=tokens[:2]
    return tuple(reversed(tokens) if left else tokens)

def reviewed_context_hint(key,left,right):
    """Small reviewed colloquial patterns; never auto-commit these hints."""
    if key=="naye" and len(right)>=2 and right[0] in {"کپڑے","جوتے","دوست","مکان","گھر"} and right[1] in {"پہنوں","خریدوں","لوں","بناؤں","دیکھوں","لائیں"}:
        return "نئے"
    if key=="aam":
        if left and left[-1] in {"میں","ہم","تم","وہ","آپ"} and right and right[0] in {"کھاتا","کھاتی","کھاتے","کھاؤں","کھائیں","خریدتا","خریدتی"}:return "آم"
        if right and right[0] in {"آدمی","لوگ","طور","حالات","بات","رواج"}:return "عام"
    if key=="hal" and len(left)>=2 and left[-2] in {"آپ","تم","اس","ان","میرا","میری"} and left[-1]=="کا" and right and right[0] in {"کیسا","کیا"}:return "حال"
    if key=="sher":
        if right and right[0] in {"سناؤ","پڑھو","لکھو","سنائیں","پڑھیں"}:return "شعر"
        if "جنگل" in left or right and right[0] in {"دھاڑتا","دھاڑا","شکار"}:return "شیر"
    if key=="tek" and left and left[-1]=="جب" and tuple(right[:2]) in {("ہو","جاؤ"),("ہو","جائیں"),("ہو","گیا"),("ہو","گئے")}:return "ٹھیک"
    return None

def contextual_preference_key(word,left,right):
    # Only store a tiny local neighbouring window, not full prose.
    return "|".join((normalise_roman(word)," ".join(left)," ".join(right))) if left or right else ""

def contextual_result(word,result,left,right,model=None,known=None,preferences=None):
    """Rank a bounded candidate list with a surrounding sentence context.

    Trusted personal entries always win. Unvetted phonetic guesses are never
    auto-committed; even corpus matches need strong positive evidence.
    """
    if not result.choices or result.source=="Personal dictionary":return result
    key=normalise_roman(word)
    if key in CONTEXT_ALTERNATES:
        choices=CONTEXT_ALTERNATES[key]
        # Reviewed grammatical cues for the ubiquitous conjunction کہ.
        # These work immediately, even while the corpus model loads.
        speech={"کہا","کہیے","کہیں","کہتا","کہتی","کہتے","بتایا","پوچھا","سوچا","لگا","مانا","لکھا","سنا","فرمایا"}
        phrases={("پتا","ہے"),("پتہ","ہے"),("معلوم","ہے"),("امید","ہے"),("لگتا","ہے"),("سنا","ہے"),("جانتے","ہیں"),("جانتا","ہوں"),("کہا","تھا")}
        if left and (left[-1] in speech or tuple(left[-2:]) in phrases):
            return RomanResult(("کہ","کے"),True,"Context match")
        # Strong possessive pronoun cues preserve fluent typing. Otherwise
        # ask the corpus which sense fits, and leave weak matches for choice.
        if left and left[-1] in {"آپ","اس","ان","کس","جس","جن","کسی"}:
            return RomanResult(("کے","کہ"),True,"Context match")
        if model is not None and (left or right):
            rank=model.rank(choices,left,right)
            if rank.strong_two_sided or rank.strong_left:
                return RomanResult(rank.choices,True,"Context match")
            if rank.observed:choices=rank.choices
        preferred=(preferences or {}).get(contextual_preference_key(word,left,right))
        if preferred in choices:
            return RomanResult((preferred,*[v for v in choices if v!=preferred]),False,"Learned context")
        return RomanResult(choices,False,"Context suggestion" if left or right else "Spelling variants")
    choices=result.choices
    hint=reviewed_context_hint(key,left,right)
    if hint in choices:
        return RomanResult((hint,*[v for v in choices if v!=hint]),False,"Context suggestion")
    # Pronoun cue is a preference only, not a definitive grammatical decision.
    if key=="naye" and left and left[-1] in {"میں","ہم","آپ","تم","اس","ان","کس","جن","جس"}:
        choices=("نے","نئے")
    preferred=(preferences or {}).get(contextual_preference_key(word,left,right))
    if preferred in choices and key in CONTEXT_SENSITIVE:
        # A learned preference changes ranking only. It cannot force the
        # wrong sense when a different context appears.
        return RomanResult((preferred,*[v for v in choices if v!=preferred]),False,"Learned context")
    if model is None or not (left or right):
        return RomanResult(choices,result.automatic,result.source)
    # Keep the precise, curated dictionary entries (and learned overrides)
    # authoritative. Context is meant to disambiguate, not replace them with
    # statistically popular unrelated words.
    if result.automatic:return RomanResult(choices,True,result.source)
    rank=model.rank(choices,left,right)
    if not rank.observed:return RomanResult(choices,False,result.source)
    # An ambiguous word with just left context may still be followed by
    # something unexpected: e.g. میں نئے کپڑے vs میں نے کام کیا.
    # Require corroborating right context before auto-committing it.
    exact=result.source=="Expanded dictionary"
    supported=all(known(w) for w in URDU_TOKEN.findall(rank.choices[0])) if known else False
    automatic=(supported and ((exact and rank.strong_left) or
               ((exact or key in AMBIGUOUS_ROMAN) and rank.strong_two_sided)))
    return RomanResult(rank.choices,automatic,"Context match" if automatic else "Context suggestion")

def contextual_starter_lookup(word,custom=None,before="",after="",preferences=None):
    result=starter_lookup(word,custom)
    return contextual_result(word,result,context_words(before,custom),context_words(after,custom,left=False),preferences=preferences)

def ending_compatible(key: str, word: str) -> bool:
    # In colloquial Roman Urdu -ay/-ey and -i/-ee encode different endings.
    # Never auto-select a feminine or unrelated noun simply because y ~ i.
    if key.endswith(("ay", "ey")):
        return word.endswith("ے")
    if key.endswith(("ein", "ain", "ayn")):
        return word.endswith("یں")
    return True


# Tuned on scripts/evaluate_sentences.py's development sentences only.
PRIOR_WEIGHT=0.8
ATTESTED_BONUS=3.0
CONTEXT_WEIGHT=0.6
WORST_PER_LETTER=3.0

@dataclass(frozen=True)
class Issue:
    start: int
    end: int
    word: str

class UrduLanguage:
    def __init__(self, directory=ASSETS):
        directory=Path(directory)
        self.words: set[str]=set()
        self.freq: dict[str,int]={}
        self.roman: dict[str,list[str]]={}
        self.user_words: set[str]=set()
        self.ignored: set[str]=set()
        self.roman, self.inflections = curated_vocabulary(directory)
        # The dictionary is a standalone LGPL lexical resource; affix rules in
        # this historical release are commented out. Read literal entries.
        with gzip.open(directory/"ur.dic.gz","rt",encoding="utf-8-sig") as f:
            next(f,None)
            for line in f:
                raw=line.strip().split("/",1)[0]
                norm=normalise_urdu(raw)
                if URDU_TOKEN.fullmatch(norm):self.words.add(norm)
        for line in (directory/"urdu_frequency.txt").read_text(encoding="utf-8").splitlines():
            try:w,n=line.rsplit(" ",1);w=normalise_urdu(w);n=int(n)
            except ValueError:continue
            if URDU_TOKEN.fullmatch(w):
                self.freq[w]=max(n,self.freq.get(w,0))
        # Only vetted first choices become dictionary entries, not alternate
        # spellings that might be typing errors.
        for variants in self.roman.values():
            for w in URDU_TOKEN.findall(variants[0]):
                self.words.add(normalise_urdu(w))
        for v in CORRECTIONS.values():
            self.words.update(normalise_urdu(w) for w in URDU_TOKEN.findall(v))
        self.expanded,self.expanded_pair_count=self.load_expanded(directory)
        self.context_model=ContextModel(directory/"context")
        self.reader=self.make_reader(directory)
        self.expanded_aliases=defaultdict(list)
        for key in self.expanded:
            if len(key)>=3:
                self.expanded_aliases[self.vowel_shape(key)].append(key)
        self.aliases=defaultdict(list)
        for key,values in self.roman.items():
            self.aliases[roman_shape(key)].append((key,values[0]))
        # One-edit spelling index over curated Roman forms. This catches
        # dropped/extra/reversed letters even if the consonant skeleton changed.
        self.typo_index=defaultdict(set)
        for key in self.roman:
            if len(key)>=3 and key.isascii() and key.isalpha():
                for variant in deletions(key):
                    self.typo_index[variant].add(key)
        self.index=defaultdict(list)
        for w in self.words:
            if w in CORRECTIONS or len(w)<2:continue
            rep=romanised(w)
            sig=skeleton(rep)
            if len(sig)>=2:
                self.index[sig].append((w,roman_shape(rep)))
        # Pre-sort buckets with a stable, frequency-based preference to bound
        # work for extraordinarily ambiguous short skeletons.
        for entries in self.index.values():
            entries.sort(key=lambda x:(-self.freq.get(x[0],0),x[0]))

    def make_reader(self,directory):
        """Statistical reader over every bundled Urdu word, commonest first."""
        # Corpus sizes put the two frequency lists on one scale; a small floor
        # keeps rare dictionary words reachable, attested ones ahead.
        listed=sum(self.freq.values()) or 1
        tokens=self.context_model.metadata.get("training_tokens") or 1
        unigram=self.context_model.unigram
        attested={normalise_urdu(w) for values in self.expanded.values() for w in values}
        # A word cannot start with a bare hamza seat; skip such list errors.
        vocabulary={w for w in self.words|set(self.freq)|set(unigram)|attested
                    if URDU_TOKEN.fullmatch(w) and w[0] not in "ئءؤںھےۓ" and w not in CORRECTIONS}
        return Transliterator(directory/"translit.tsv.gz",
            {w:PRIOR_WEIGHT*math.log(unigram.get(w,0)/tokens/2+self.freq.get(w,0)/listed/2+
                                     (4e-7 if w in self.words else 2e-7)) for w in vocabulary})

    def read(self,key,result):
        """Re-rank a list of guesses with the statistical reader."""
        scored={}
        for value,word in self.reader.words(key):scored[word]=value
        exact=[normalise_urdu(w) for w in self.expanded.get(key,())]
        for word in exact:
            if word in self.reader.prior and word not in scored:
                scored[word]=self.reader.score(key,word)+self.reader.prior[word]
        for word in exact:
            if word in scored:scored[word]+=ATTESTED_BONUS
        if not scored:
            guess=self.reader.spell(key)
            return RomanResult(tuple(dict.fromkeys([*result.choices,*([guess] if guess else [])]))[:6],False,result.source or "Phonetic guess")
        ranked=sorted(scored.items(),key=lambda x:(-x[1],x[0]))
        best=ranked[0][1]
        good=[(w,v) for w,v in ranked if v>=best-9][:6]
        confident=best>=-WORST_PER_LETTER*len(key)-4
        if not confident:
            # A loose match is probably a name or a foreign word.
            guess=self.reader.spell(key)
            words=dict.fromkeys([*([guess] if guess else []),*result.choices[:3],*(w for w,_ in good)])
            return RomanResult(tuple(words)[:6],False,"Phonetic guess" if not result.choices else result.source)
        # Keep reviewed typo repairs visible after the best readings.
        words=dict.fromkeys([*(w for w,_ in good[:4]),*result.choices[:2],*(w for w,_ in good)])
        choices=tuple(words)[:6]
        floor=good[-1][1]-1
        return RomanResult(choices,False,result.source if result.source.startswith("Expanded") else "Statistical match",
                           True,tuple(scored.get(w,floor) for w in choices))

    @staticmethod
    def vowel_shape(key):
        # Collapse only repeated vowels, not consonants or distinct vowels.
        return re.sub(r"([aeiou])\1+",r"\1",key)

    def load_expanded(self,directory):
        """Load independently licensed attested and mined candidates.

        These are not curated auto-corrections or verified spelling entries.
        Keep human-attested pairs ahead of mined pairs and rank equal-source
        matches by corpus score and known Urdu word frequency.
        """
        entries=defaultdict(dict)
        for path in sorted((directory/"aksharantar").glob("*.tsv.gz")):
            priority=0 if path.name.startswith("dakshina-") else 1
            with gzip.open(path,"rt",encoding="utf-8") as f:
                for line in f:
                    key,word,score=line.rstrip("\n").split("\t")
                    if not re.fullmatch("[a-z]{2,40}",key) or not URDU_TOKEN.fullmatch(word):continue
                    if word in CORRECTIONS:continue
                    rank=(priority,-int(score),-self.freq.get(word,0),word)
                    entries[key][word]=min(rank,entries[key].get(word,rank))
        count=sum(len(values) for values in entries.values())
        return {key:tuple(sorted(values,key=values.get)) for key,values in entries.items()},count

    def known(self, word: str) -> bool:
        n=normalise_urdu(word)
        if len(n)<2 or n in self.user_words or n in self.ignored:return True
        return n not in CORRECTIONS and n in self.words

    def issues(self, text: str):
        for m in URDU_TOKEN.finditer(text):
            if not self.known(m.group()):
                yield Issue(m.start(),m.end(),m.group())

    def typo_candidates(self, key):
        if not 4<=len(key)<=32 or not key.isalpha():return ()
        neighbours=set(self.typo_index.get(key,()))
        for variant in deletions(key):
            neighbours.update(self.typo_index.get(variant,()))
            if variant in self.roman:neighbours.add(variant)
        scored={}
        for spelling in neighbours:
            if edit_distance(key,spelling)!=1:continue
            word=self.roman[spelling][0]
            if not ending_compatible(key,word):continue
            frequency=sum(math.log1p(self.freq.get(w,0)) for w in word.split())
            score=(-frequency, word)
            scored[word]=min(score,scored.get(word,score))
        return tuple(sorted(scored,key=scored.get)[:6])

    @lru_cache(maxsize=4096)
    def _lookup(self, key: str) -> RomanResult:
        result=self._listed(key)
        if (result.automatic or key in AMBIGUOUS_ROMAN or key in self.inflections
                or not re.fullmatch("[a-z']{2,32}",key)):return result
        return self.read(key.replace("'",""),result)

    def _listed(self, key: str) -> RomanResult:
        if key in AMBIGUOUS_ROMAN:
            return RomanResult(AMBIGUOUS_ROMAN[key],False,"Spelling variants")
        explicit=self.roman.get(key)
        if explicit:
            vals=[explicit[0]]+[x for x in explicit[1:] if all(self.known(w) for w in URDU_TOKEN.findall(x))]
            return RomanResult(tuple(dict.fromkeys(vals))[:6],True,"Dictionary")
        if key in self.inflections:
            return RomanResult(self.inflections[key][:6],False,"Inflection variants")
        shape=roman_shape(key)
        aliases=[(k,v) for k,v in self.aliases.get(shape,[]) if ending_compatible(key,v)]
        exact=self.expanded.get(key,())
        if aliases:
            vals=tuple(dict.fromkeys(v for _,v in aliases))
            if exact and any(v not in vals for v in exact):
                return RomanResult(tuple(dict.fromkeys((*vals,*exact)))[:6],False,"Expanded dictionary")
            return RomanResult(vals[:6],len(vals)==1,"Spelling variant")
        if exact:
            return RomanResult(exact[:6],False,"Expanded dictionary")
        if len(key)<3 or len(key)>40 or not re.fullmatch("[a-z']+",key):
            return RomanResult((),False,"")
        variants=tuple(dict.fromkeys(
            word for spelling in self.expanded_aliases.get(self.vowel_shape(key),())
            for word in self.expanded[spelling] if ending_compatible(key,word)))
        if variants:
            vals=tuple(sorted(variants,key=lambda w:(-self.freq.get(w,0),w)))
            return RomanResult(vals[:6],False,"Expanded spelling variants")
        sig=skeleton(key)
        near=self.typo_candidates(key)
        ranked=[]
        for word,rep in self.index.get(sig,[])[:250]:
            # Short vowels are normally unwritten, and consonant skeleton
            # often has several valid interpretations. Rank, but don't silently
            # replace ambiguous unfamiliar words.
            dist=edit_distance(shape,rep)
            score=dist - min(0.85,math.log1p(self.freq.get(word,0))/12)
            if not ending_compatible(key,word):
                score+=2
            elif key.endswith(("nay", "ney", "tay", "tey")):
                # A preference rather than a filter: batay may be بتائے.
                suffix = "نے" if key.endswith(("nay", "ney")) else "تے"
                if not word.endswith(suffix):
                    score+=0.5
            ranked.append((score,dist,word))
        ranked.sort()
        # Put nearby trusted mappings before broad unvetted dictionary
        # guesses, but require explicit selection for typo suggestions.
        choices=tuple(dict.fromkeys([*near,*(x[2] for x in ranked[:6])]))[:6]
        # Unvetted skeleton matches are suggestions, never automatic. Their
        # stripped vowels cannot reliably distinguish names, English or verbs.
        automatic=False
        if choices:
            return RomanResult(choices,automatic,"Spelling suggestions" if near else "Phonetic dictionary")
        # An unfamiliar name may not appear in the dictionary. A phonetic
        # approximation is displayed only, never automatically committed.
        approximate=self.approximate(key)
        return RomanResult((approximate,) if approximate else (),False,"Phonetic guess")

    def lookup(self, word, custom=None):
        key=normalise_roman(word)
        result=self._lookup(key)
        if custom and key in custom and custom[key]:
            return RomanResult(tuple(dict.fromkeys([custom[key],*result.choices]))[:6],True,"Personal dictionary")
        return result

    def lookup_contextual(self,word,custom=None,before="",after="",preferences=None):
        left=context_words(before,custom);right=context_words(after,custom,left=False)
        result=self.lookup(word,custom)
        if result.scores and not result.automatic:
            return self.weigh_context(result,left,right)
        return contextual_result(word,result,left,right,self.context_model,self.known,preferences)

    def weigh_context(self,result,left,right):
        """Combine spelling evidence with the neighbouring Urdu words."""
        model=self.context_model
        def fit(word):
            total=0.0
            if left:
                total+=math.log1p(model.bigram.get((left[-1],word),0))
                if len(left)>1:total+=math.log1p(model.trigram.get((*left,word),0))
            if right:total+=math.log1p(model.bigram.get((word,right[0]),0))
            return total
        fits={w:fit(w) for w in result.choices}
        if not any(fits.values()):return result
        ranked=sorted(zip(result.choices,result.scores),key=lambda x:-(x[1]+CONTEXT_WEIGHT*fits[x[0]]))
        choices=tuple(w for w,_ in ranked)
        source=result.source if choices[0]==result.choices[0] else "Context suggestion"
        return RomanResult(choices,False,source,True,tuple(v for _,v in ranked))

    def commits(self,word,result,full):
        """Should this reading replace the word without asking?"""
        if not result.choices:return False
        if result.automatic:return True
        if not full or (len(word)>1 and word.isupper()):return False
        return result.confident or normalise_roman(word) in CONTEXT_SENSITIVE or result.source=="Inflection variants"

    @staticmethod
    def approximate(key):
        if (not re.fullmatch("[a-z']{3,32}",key) or
            not any(c in key for c in "aeiou")):return ""
        multi={"chh":"چھ","kh":"خ","gh":"غ","sh":"ش","ch":"چ","bh":"بھ","ph":"پھ","dh":"دھ","th":"تھ","jh":"جھ","aa":"ا","ee":"ی","ii":"ی","oo":"و","uu":"و","ai":"ی","ay":"ے","au":"و"}
        single={"b":"ب","p":"پ","t":"ت","d":"د","j":"ج","r":"ر","z":"ز","s":"س","f":"ف","q":"ق","k":"ک","g":"گ","l":"ل","m":"م","n":"ن","h":"ہ","w":"و","v":"و","y":"ی","c":"ک","x":"کس","'":"ع","o":"و","u":"و"}
        output=[];i=0
        while i<len(key):
            t=next((x for x in sorted(multi,key=len,reverse=True) if key.startswith(x,i)),None)
            if t:output.append("آ" if i==0 and t=="aa" else multi[t]);i+=len(t);continue
            c=key[i]
            if c in "aei":
                output.append(("ا" if c=="a" else "ا") if i==0 else ("ا" if c=="a" and i==len(key)-1 else "ی" if c=="i" and i==len(key)-1 else "ے" if c=="e" and i==len(key)-1 else ""))
            else:output.append(single.get(c,""))
            i+=1
        return "".join(output)

    def convert_text(self, text: str, custom=None,*,context=True,preferences=None,full=False) -> str:
        # Decode the selected text left-to-right, with trusted Roman/Urdu
        # lookahead. Preserve uncertain tokens, spacing, identifiers and URLs.
        if full:
            text=plain_roman(text)
            def joined(m):
                first,second=(self.convert_text(m.group(i),custom,full=True) for i in (1,3))
                if first.isascii() or second.isascii():return m.group()
                return first+" و "+second if m.group(2)=="o" else add_izafat(first)+" "+second
            text=IZAFAT.sub(joined,text)
        parts=[];tail="";pos=0
        def append(value):
            nonlocal tail
            parts.append(value);tail=(tail+value)[-500:]
        for m in ROMAN_TOKEN.finditer(text):
            append(text[pos:m.start()])
            area=text[max(0,m.start()-12):m.end()+12]
            protected=((m.start()>0 and text[m.start()-1].isalnum()) or
                       (m.end()<len(text) and text[m.end()].isalnum()) or
                       "://" in area or "@" in area)
            result=None if protected else (self.lookup_contextual(m.group(),custom,tail,text[m.end():m.end()+500],preferences) if context else self.lookup(m.group(),custom))
            phrase=None if protected or (custom and normalise_roman(m.group()) in custom) else phrase_reading(m.group(),tail)
            if phrase:
                lead,value=phrase
                whole="".join(parts);parts[:]=[whole[:-len(lead)]];tail=tail[:-len(lead)]
                append(value)
            else:append(result.choices[0] if result and self.commits(m.group(),result,full) else m.group())
            pos=m.end()
        append(text[pos:])
        return "".join(parts)

    def learn(self, word: str):
        n=normalise_urdu(word)
        if n and URDU_TOKEN.fullmatch(n):self.user_words.add(n)

    def suggest(self, word: str, limit=6):
        w=normalise_urdu(word)
        if not w or len(w)>32:return []
        explicit=CORRECTIONS.get(w)
        edits=set()
        for i in range(len(w)+1):
            a,b=w[:i],w[i:]
            if b:
                edits.add(a+b[1:])
                if len(b)>1:edits.add(a+b[1]+b[0]+b[2:])
                edits.update(a+c+b[1:] for c in ALPHABET)
            edits.update(a+c+b for c in ALPHABET)
        edits.discard(w)
        valid=[e for e in edits if e not in CORRECTIONS and (e in self.words or e in self.user_words)]
        valid.sort(key=lambda e:(-self.freq.get(e,0),0 if e[0]==w[0] else 1,e))
        result=list(dict.fromkeys(([explicit] if explicit else [])+valid))
        if not result and len(w)>=4:
            # Only scan matching initials and similar lengths for distance-2
            # fallbacks. This runs on demand, not on each document keystroke.
            close=[]
            for x in self.words:
                if x not in CORRECTIONS and x[:1]==w[:1] and abs(len(x)-len(w))<=2:
                    if edit_distance(w,x)<=2:close.append(x)
            close.sort(key=lambda e:(-self.freq.get(e,0),e))
            result=close[:limit]
        return result[:limit]

@lru_cache(maxsize=1)
def language():
    return UrduLanguage()
