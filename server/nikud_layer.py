"""Respect explicit Hebrew niqqud (vocalized input words) for HebVoice / BlueV3.

Constat mesure : le G2P RenikudPlus ne suit pas le nikoud donne en entree, il DEVINE selon la phrase (« נִרְשַׁמְתָּ » sort
nirshemet seul et nirshamta dans une phrase longue ; « לַשֵּׁרוּת » sort lasharut ou lasarut ; « סֻלָּמִית » sort salamit).
Phonikud (regles nikoud -> phonemes) suit les voyelles mais accentue toujours la fin (sefér), avale les shva (lhatraot)
et lit tout kamatz « a » (kal). Aucun des deux ne suffit seul.

Principe : pour chaque mot ENTIEREMENT vocalise, les VOYELLES viennent du nikoud (Phonikud) ; l'ACCENT, le shva initial et
le kamatz katan viennent du G2P quand il est compatible, sinon de regles. Si le G2P disait deja ce que le nikoud ecrit,
sa sortie est rendue telle quelle (audio inchange). Mot nu ou a moitie vocalise : inchange.

Sans modele : `apply(norm, ph)` prend le texte normalise et la sortie `<he>...</he>` du G2P. Tests : test_nikud_layer.py.
"""
import re

try:
    import phonikud
    AVAILABLE = True
except Exception:  # noqa: BLE001 - la lecture doit continuer sans la couche (visible dans /health)
    phonikud = None
    AVAILABLE = False

SHVA, KAMATZ, KAMATZ_KATAN, METEG = "ְ", "ָ", "ׇ", "ֽ"
SEGOL, TSERE, PATAH, HOLAM, HIRIQ, DAGESH = "\u05B6", "\u05B5", "\u05B7", "\u05B9", "\u05B4", "\u05BC"
_ONSETS = set("bvdhzχtjklmnsfpɡʁʃʒw") | {"ts", "tʃ", "dʒ"}
VOWEL_SIGNS = set("ְֱֲֳִֵֶַָׇֹֺֻ")
MARKS = VOWEL_SIGNS | set("ּֽֿׁׂ")
LETTERS = set(chr(c) for c in range(0x05D0, 0x05EB))
MATRES = set("אהוי")
GUTTURALS = set("אהעח")
SONORANTS = set("ילמנר")
_CANTILLATION = re.compile("[\u0591-\u05AF\u05BD]")
_CORE = re.compile("[\u05B0-\u05EA'\u05F3]+")
_PH_CORE = re.compile(r"^([^\w]*)(.*?)([^\w]*)$", re.S)
_VOWELS = "aeiou"
STRESS = "ˈ"
_PREFIX = {"ו": "v[aeiou]|u", "ב": "[bv][aeiou]?", "ל": "l[aeiou]?", "כ": "[kχ][aeiou]?", "מ": "m[aeiou]?",
           "ש": "ʃ[aeiou]?", "ה": "h[aeiou]?"}
_SKIP = {"יהוה"}   # le Nom : jamais reconstruit depuis ses voyelles ecrites


def _units(word):
    """[(lettre, marques)] ; le geresh reste colle a sa lettre."""
    out = []
    for ch in word:
        if ch in LETTERS:
            out.append([ch, ""])
        elif out:
            out[-1][1] += ch
    return out


def _vav_vowel(unit):
    """« וֹ » (holam) ou « וּ » (shuruk) sans autre voyelle : le vav PORTE la voyelle de la consonne precedente."""
    letter, marks = unit
    return letter == "ו" and (HOLAM in marks or DAGESH in marks) and not any(m in VOWEL_SIGNS and m != HOLAM for m in marks)


def fully_vocalized(word):
    """Vrai si chaque consonne porte une voyelle/shva, ou est suivie d'un vav-voyelle (וֹ/וּ), ou termine le mot.
    Les lettres א/ה/ו/י peuvent rester nues A L'INTERIEUR du mot (quiescentes), jamais en tete : une 1re lettre sans
    marque est un prefixe NU colle a un mot vocalise (« הפַקְס », « בוִירְטוּאַל »), traite a part."""
    u = _units(word)
    if len(u) < 2 or not any(m in VOWEL_SIGNS for _, marks in u for m in marks):
        return False
    for i, (letter, marks) in enumerate(u):
        if any(m in VOWEL_SIGNS for m in marks) or i == len(u) - 1:
            continue
        if i == 0 and letter == "ו" and DAGESH in marks:
            continue
        if _vav_vowel(u[i + 1]) or (i > 0 and letter in MATRES):
            continue
        return False
    return True


def _plain(ph):
    """Forme de comparaison : sans accent, sans coup de glotte, « ej » = « e »."""
    return ph.replace(STRESS, "").replace("ʔ", "").replace("ej", "e")


def _lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _rules(word):
    return phonikud.phonemize(word, predict_stress=False, use_expander=False)


def _build(u, vocal, katan):
    out = []
    for i, (letter, marks) in enumerate(u):
        if i in katan:
            marks = marks.replace(KAMATZ, KAMATZ_KATAN)
        if i in vocal:
            marks = marks.replace(SHVA, SHVA + METEG)
        out.append(letter + marks)
    return "".join(out)


def _stress_penult(u):
    """Formes dont l'ecriture seule donne l'accent sur l'avant-derniere syllabe : segoles (סֵפֶר, בֹּקֶר, נַעַר), duel -ayim."""
    vow = [(i, [m for m in marks if m in VOWEL_SIGNS and m != SHVA]) for i, (_, marks) in enumerate(u)]
    vow = [(i, v[0]) for i, v in vow if v]
    if len(vow) < 2:
        return False
    (_, v1), (i2, v2) = vow[-2], vow[-1]
    if v2 == SEGOL and v1 in (SEGOL, TSERE, HOLAM):
        return True
    if v2 == PATAH and v1 == PATAH and DAGESH not in u[i2][1] and (u[i2][0] in GUTTURALS or u[-1][0] in GUTTURALS):
        return True
    return v2 == HIRIQ and v1 == PATAH and u[-1][0] == "ם" and u[i2][0] == "י"


def _stem_shva_vocal(u, i, guess_plain):
    """Shva en tete de mot (i=0) ou en tete de radical apres un prefixe (i=1) : se prononce-t-il « e » ?"""
    letter = u[i][0]
    if letter in SONORANTS or letter == "ו" or u[i + 1][0] in "אהע":
        return True
    if i != 0:
        return False
    first = next((k for k, ch in enumerate(guess_plain) if ch in _VOWELS), None)   # le G2P connait le prefixe (be-, ke-)
    if first is None or guess_plain[:first] not in _ONSETS:
        return False
    return letter in "בכ" or guess_plain[first] == "e"


def _place_stress(cand, index):
    seen = -1
    for pos, ch in enumerate(cand):
        if ch in _VOWELS:
            seen += 1
            if seen == index:
                return cand[:pos] + STRESS + cand[pos:]
    return cand


def word_phonemes(word, guess):
    """Phonemes du mot vocalise `word`, `guess` = ce que le G2P en disait. Rend `guess` si rien a corriger."""
    word = _CANTILLATION.sub("", word)
    letters_only = "".join(l for l, _ in _units(word))
    if not AVAILABLE or letters_only in _SKIP:
        return guess
    if not fully_vocalized(word):
        # Prefixe NU colle a un mot vocalise (« הפַקְס », « לפַקְס », « בוִירְטוּאַל ») : le prefixe reste celui du G2P,
        # le reste du mot suit ses voyelles ecrites.
        u = _units(word)
        if len(u) >= 3 and u[0][0] in _PREFIX and not any(m in VOWEL_SIGNS for m in u[0][1]):
            head = re.match(_PREFIX[u[0][0]], guess)
            if head and head.end() < len(guess):
                rest = "".join(letter + marks for letter, marks in u[1:])
                return guess[:head.end()] + word_phonemes(rest, guess[head.end():])
        return guess
    u = _units(word)
    target = _plain(guess)
    vocal, katan = set(), set()
    # shva certains : 2e de deux shva consecutifs, ou sous la 1re de deux consonnes identiques
    for i in range(1, len(u) - 1):
        # ⛔ pas pour י/ו doubles (graphie pleine « מֵיְיל » : 25/11, le nom du service sortait « mejel »)
        if SHVA in u[i][1] and (SHVA in u[i - 1][1] or (u[i][0] == u[i + 1][0] and u[i][0] not in "וי")):
            vocal.add(i)
    # shva de tete : du mot, ou du radical apres un prefixe (lettre a dagesh apres ה/ש/מ..., ou apres « וּ »)
    if SHVA in u[0][1] and _stem_shva_vocal(u, 0, target):
        vocal.add(0)
    if len(u) > 2 and SHVA in u[1][1] and SHVA not in u[0][1] and (DAGESH in u[1][1] or (u[0][0] == "ו" and DAGESH in u[0][1])):
        if _stem_shva_vocal(u, 1, target):
            vocal.add(1)
    best = _plain(_rules(_build(u, vocal, katan)))
    # kamatz katan : seulement en syllabe fermee (lettre suivante avec shva, ou syllabe finale fermee par consonne nue :
    # כָּל, לְכָל, בְּכָל, מִכָּל) and when the G2P outputs o
    for i, (_, marks) in enumerate(u[:-1]):
        closed = SHVA in u[i + 1][1] or (i == len(u) - 2 and not u[-1][1].strip(DAGESH + "\u05C1\u05C2"))
        if KAMATZ in marks and closed:
            trial = _plain(_rules(_build(u, vocal, katan | {i})))
            if _lev(trial, target) < _lev(best, target):
                katan.add(i)
                best = trial
    if best == target:
        return guess
    cand = _rules(_build(u, vocal, katan))
    n = sum(ch in _VOWELS for ch in cand)
    # accent : la forme ecrite quand elle est sans equivoque (segoles, -ayim), sinon la place donnee par le G2P,
    # comptee depuis la FIN du mot (les voyelles ajoutees ou retirees le sont surtout au debut), sinon la fin
    g = guess.replace("ej", "e")
    if n >= 2 and _stress_penult(u):
        index = n - 2
    elif STRESS in g:
        index = n - 1 - sum(ch in _VOWELS for ch in g[g.index(STRESS):][2:])
    else:
        index = n - 1
    return _place_stress(cand, min(max(index, 0), n - 1))


def apply(norm, ph):
    """`norm` = texte normalise (nikoud conserve), `ph` = sortie du G2P. Rend `ph` corrige mot a mot, ou tel quel."""
    if not AVAILABLE or not any(c in VOWEL_SIGNS for c in norm):
        return ph
    m = re.fullmatch(r"(<he>)(.*)(</he>)", ph, re.S)
    if not m:
        return ph
    words, tokens = norm.split(), m.group(2).split(" ")
    if len(words) != len(tokens):
        return ph
    out = []
    for word, token in zip(words, tokens):
        cores = _CORE.findall(_CANTILLATION.sub("", word))
        pm = _PH_CORE.match(token)
        if len(cores) == 1 and pm and pm.group(2) and any(c in VOWEL_SIGNS for c in cores[0]):
            token = pm.group(1) + word_phonemes(cores[0], pm.group(2)) + pm.group(3)
        out.append(token)
    return m.group(1) + " ".join(out) + m.group(3)
