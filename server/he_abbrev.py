"""Hebrew abbreviations and single-letter expansion for HebVoice / BlueV3.

Mesure qui motive : sur 122 862 lectures en hebreu de la clientele en 24 h, 3,4 % contiennent une abreviation (6 046
occurrences, 1 000 formes). Le G2P les lit comme des MOTS : « בעז"ה » -> beaza, « אי"ה » -> aya, « ע"י » -> i,
« ביהמ"ד » -> behamad, « כ"ד » -> kad, « בנוב' » (notre propre format de date, 1 607 fois) -> benov.

Ce module remplace, AVANT le moteur, les formes sures par leurs mots :
  1. table ABBR (developpement en clair) ;
  2. mois abreges « בנוב' » -> בנובמבר ;
  3. annees « תשפ"ז » -> mot vocalise « tashpaz » ;
  4. nombres en lettres « י"ד », « ט"ו », « כ"ד » et lettre seule « ד' » -> NOMS des lettres (yud dalet), comme on les dit ;
  5. « ה' » -> « השם », sauf apres un mot d'enumeration (יום ה', פרק ה') -> « he ».
Une abreviation INCONNUE est laissee telle quelle (beaucoup se disent comme un mot : חב"ד, צה"ל, רש"י, דו"ח).
Prefixes ו/ב/ל/כ/מ/ש/ה acceptes devant une forme connue (« בארה"ב », « לביד"צ », « והרה"ג »).
Tests : test_he_abbrev.py (sans modele).
"""
import re

_Q = '"״”“'
_G = "'׳’"
PREFIX = "ובלכמשה"

ABBR = {
    # ---- formules
    'בעז"ה': "בעזרת השם", 'בע"ה': "בעזרת השם", 'בעזהי"ת': "בעזרת השם יתברך", 'אי"ה': "אם ירצה השם",
    'בל"נ': "בלי נדר", 'ב"ה': "ברוך השם", 'ח"ו': "חס ושלום", 'רח"ל': "רחמנא ליצלן", 'ייש"כ': "יישר כוח",
    'הבעל"ט': "הבא עלינו לטובה", 'כוח"ט': "כתיבה וחתימה טובה", 'כט"ס': "כל טוב סלה",
    'בשעטו"מ': "בשעה טובה ומוצלחת", 'לק"י': "לישועתך קיוויתי השם",
    # ---- le Nom
    'הקב"ה': "הקדוש ברוך הוא", 'השי"ת': "השם יתברך",
    # ---- personnes
    'זצ"ל': "זכר צדיק לברכה", 'ז"ל': "זכרונו לברכה", 'ע"ה': "עליו השלום", 'זי"ע': "זכותו יגן עלינו",
    'זיע"א': "זכותו יגן עלינו אמן", 'הי"ו': "השם ישמרהו ויחייהו",
    'הרה"ג': "הרב הגאון", 'הגה"צ': "הגאון הצדיק", 'הרה"ק': "הרב הקדוש", 'הרה"צ': "הרב הצדיק", 'הרה"ח': "הרב החסיד",
    'כ"ק': "כבוד קדושת", 'מו"ה': "מורנו הרב", 'מו"צ': "מורה צדק", 'אב"ד': "אב בית דין", 'גאב"ד': "גאון אב בית דין",
    'דומ"ץ': "דיין ומורה צדק", 'ת"ח': "תלמיד חכם", 'יו"ר': "יושב ראש",
    # Standard Hebrew abbreviation expansion.
    'אר"י': "אלוקי רבי יצחק",
    # ---- lieux et institutions
    'ביהמ"ד': "בית המדרש", 'ביכנ"ס': "בית הכנסת", 'בי"ד': "בית דין", 'ב"ד': "בית דין", 'ביד"צ': "בית דין צדק",
    'ת"ת': "תלמוד תורה", 'ארה"ב': "ארצות הברית", 'ת"ד': "תא דואר", 'ת"ז': "תעודת זהות",
    # ---- temps
    'שב"ק': "שבת קודש", 'ש"ק': "שבת קודש", 'עש"ק': "ערב שבת קודש", 'מוצ"ש': "מוצאי שבת", 'מוצש"ק': "מוצאי שבת קודש",
    'יו"ט': "יום טוב", 'ר"ח': "ראש חודש", 'לפנה"צ': "לפני הצהריים", 'אחה"צ': "אחר הצהריים", 'לפ"ק': "לפרט קטן",
    # ---- mots de liaison
    'ע"י': "על ידי", 'ע"פ': "על פי", 'עפ"י': "על פי", 'ע"ש': "על שם", 'אח"כ': "אחר כך", 'בד"כ': "בדרך כלל",
    'כמו"כ': "כמו כן", 'סה"כ': "סך הכל", 'רצ"ב': "רצוף בזה", 'הנ"ל': "הַנַּל", 'נ"ל': "הַנַּל",
    # ---- etude
    'ק"ש': "קריאת שמע", 'שו"ע': "שולחן ערוך", 'או"ח': "אורח חיים", 'יו"ד': "יורה דעה", 'חו"מ': "חושן משפט",
    'אה"ע': "אבן העזר", 'תנ"ך': "תַּנַּךְ",
    # ---- mesures
    'ס"מ': "סנטימטר", 'ק"מ': "קילומטר", 'ק"ג': "קילוגרם",
}
ABBR_G = {
    "רח'": "רחוב", "טל'": "טלפון", "גב'": "גברת", "מס'": "מספר", "עמ'": "עמוד", "משפ'": "משפחת", "הק'": "הקדוש",
    "דק'": "דקות", "סי'": "סימן", "סעי'": "סעיף", "אפי'": "אפילו", "פרופ'": "פרופסור", "שיחי'": "שיחיה", "הי'": "היה",
    "ינו'": "ינואר", "פבר'": "פברואר", "אפר'": "אפריל", "אוג'": "אוגוסט", "ספט'": "ספטמבר", "אוק'": "אוקטובר",
    "נוב'": "נובמבר", "דצמ'": "דצמבר",
}
# Abreviations a deux lectures courantes : jamais devinees (laissees au moteur).
LEAVE = {'ר"מ', 'ר"י', 'ר"ת', 'צ"ב', 'ש"ב', 'ב"ב', 'ח"ב', 'ע"ב', 'ע"א', 'ש"ח', 'ד"ש'}

VALUE = dict(zip("אבגדהוזחטיכלמנסעפצקרשת", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 200, 300, 400]))
FINALS = str.maketrans("ךםןףץ", "כמנפצ")
LETTER = {"א": "אָלֶף", "ב": "בֵּית", "ג": "גִּימֶל", "ד": "דָּלֶת", "ה": "הֵא", "ו": "וַו", "ז": "זַיִן", "ח": "חֵית", "ט": "טֵית",
          "י": "יוּד", "כ": "כָּף", "ל": "לָמֶד", "מ": "מֵם", "נ": "נוּן", "ס": "סָמֶךְ", "ע": "עַיִן", "פ": "פֵּא", "צ": "צָדִי",
          "ק": "קוּף", "ר": "רֵישׁ", "ש": "שִׁין", "ת": "תָּו"}
# Explicit patah ensures letter vav is read as vav rather than vov.
LETTER_CUES = {"אות", "האות", "באות", "לאות"}
ENUM_CUES = {"יום", "ביום", "ליום", "מיום", "ליל", "בליל", "כיתה", "בכיתה", "פרק", "בפרק", "סעיף", "בסעיף", "חלק", "בחלק",
             "שנה", "בשנה", "אות", "באות", "דף", "בדף", "עמוד", "בעמוד", "קומה", "בקומה", "קבוצה", "סימן", "בסימן",
             "מסכת", "שיעור", "ימי", "בימי"}
_HEB = "א-ת"
_TOKEN = re.compile(rf"^([^{_HEB}]*)([{_HEB}][{_HEB}{_Q}{_G}.]*?)([^{_HEB}{_Q}{_G}]*)$")
_MARKS = re.compile("[֑-ׇ]")


def _numeral(letters, after_cue):
    """Nombre hebraique sur : dizaine + unite (י"ד, כ"ד, ט"ו, ט"ז) ; centaine + dizaine (+ unite) seulement apres un mot
    d'enumeration (דף קכ"ג), car trois lettres sont souvent un NOM (של"ה, שי"ח)."""
    if any(c not in VALUE for c in letters):
        return False
    if letters in ("טו", "טז"):
        return True
    v = [VALUE[c] for c in letters]
    if len(v) == 2:
        return 10 <= v[0] < 100 and v[1] < 10
    if len(v) == 3 and after_cue:
        return v[0] >= 100 and ((10 <= v[1] < 100 and v[2] < 10) or letters[1:] in ("טו", "טז"))
    return False


_TO_FINAL = str.maketrans("כמנפצ", "ךםןףץ")
_DAGESH = "\u05BC"


def _year(letters):
    """« תשפז » -> mot vocalise (tashpaz), « תשפ » -> tashaf. '' si ce n'est pas une annee."""
    if not (3 <= len(letters) <= 4 and letters.startswith("תש") and all(c in VALUE for c in letters[2:])):
        return ""
    if len(letters) == 3:
        return "תַּשַׁ" + letters[2].translate(_TO_FINAL)
    mid = letters[2] + "\u05B7" + (_DAGESH if letters[2] in "בגדכפת" else "")   # ordre canonique : patah puis dagesh
    return "תַּשְׁ" + mid + letters[3].translate(_TO_FINAL)


def _expand_core(core, prev):
    """Developpement du coeur d'un mot (sans ponctuation autour), ou None s'il ne faut pas y toucher."""
    plain = _MARKS.sub("", core).translate(str.maketrans({c: '"' for c in _Q} | {c: "'" for c in _G}))
    if '"' not in plain and "'" not in plain:
        if plain in ("ת.ז.", "ת.ז"):
            return "תעודת זהות"
        return None
    for cut in (0, 1, 2):
        head, body = plain[:cut], plain[cut:]
        if cut and any(c not in PREFIX for c in head):
            break
        if body in LEAVE:
            return None
        if body in ABBR:
            return head + ABBR[body]
        if body in ABBR_G:
            return head + ABBR_G[body]
    quoted = re.fullmatch(rf'([{_HEB}]{{1,3}})"([{_HEB}])', plain)
    if quoted:
        letters = (quoted.group(1) + quoted.group(2)).translate(FINALS)
        year = _year(letters)
        if year:
            return year
        if letters == "לג":
            return "לַג"
        if _numeral(letters, prev in ENUM_CUES):
            return " ".join(LETTER[c] for c in letters)
    single = re.fullmatch(rf"([{_HEB}])'", plain)
    if single:
        c = single.group(1).translate(FINALS)
        if c == "ה":
            return LETTER["ה"] if prev in ENUM_CUES else "השם"
        if VALUE.get(c, 99) <= 10:
            return LETTER[c]
    if re.fullmatch(rf'תש"[{_HEB}]', plain):
        return _year(plain.replace('"', "").translate(FINALS))
    return None


_DOTTED = re.compile(rf"(?<![{_HEB}.])(?:[{_HEB}]\.){{2,}}(?![{_HEB}])")
_LONE = re.compile(rf"^([^{_HEB}{_Q}{_G}]*)([{_HEB}])([^{_HEB}{_Q}{_G}\u0591-\u05C7]*)$")


def lone_letters(text):
    """Standalone single Hebrew letter without geresh expands to its letter name.
    Vus dans LOGS.TTS : « ישראל ת », « מרדכי י סמט », « א » seul, « ש ה ». Une lettre-prefixe (ב ו כ ל מ ש ה) seule au milieu
    d'une phrase est un prefixe coupe (« הודעה חדשה אחת מ » + le nom, « המבצע של ה ») : laissee, sauf si le fragment n'est
    fait que de lettres seules ou dans une suite d'au moins deux lettres seules (epellation)."""
    # Initiales a points (« מ.מ. מרקוס », « י.ל. ») : chaque lettre par son nom. « ת.ז. » reste une abreviation (ABBR).
    text = _DOTTED.sub(lambda m: m.group(0) if m.group(0).startswith("ת.ז") else
                       " ".join(LETTER[c.translate(FINALS)] for c in m.group(0) if c != "."), text)
    toks = text.split(" ")
    lone = [_LONE.match(t) for t in toks]
    heb = [i for i, t in enumerate(toks) if re.search(f"[{_HEB}]", t)]
    if not heb or not any(lone[i] for i in heb):
        return text
    spelled = all(lone[i] for i in heb)
    for i in heb:
        m = lone[i]
        if not m:
            continue
        c = m.group(2).translate(FINALS)
        run = any(0 <= j < len(toks) and lone[j] for j in (i - 1, i + 1))
        named = i > 0 and toks[i - 1] in LETTER_CUES   # « האות ו » : une lettre-prefixe nommee apres « אות »
        if spelled or run or named or c not in PREFIX:
            toks[i] = m.group(1) + LETTER[c] + m.group(3)
    return " ".join(toks)


def expand(text):
    """Remplace les abreviations sures par leurs mots. Ne touche a rien d'autre."""
    text = lone_letters(text)
    if not any(c in text for c in _Q + _G) and "ת.ז" not in text:
        return text
    out, prev = [], ""
    for tok in text.split(" "):
        m = _TOKEN.match(tok)
        if m:
            core = m.group(2)
            tail = ""
            while core and core[-1] == "." and not core.startswith("ת.ז"):
                core, tail = core[:-1], "." + tail
            new = _expand_core(core, prev)
            if new is not None:
                rest = m.group(3)
                if core.startswith("ת.ז") and rest.startswith("."):
                    rest = rest[1:]                      # le point final de « ת.ז. » n'est pas une fin de phrase
                tok = m.group(1) + new + tail + rest
            prev = _MARKS.sub("", re.sub(rf"[^{_HEB}]", "", core))
        out.append(tok)
    return " ".join(out)
