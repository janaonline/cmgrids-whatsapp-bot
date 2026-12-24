"""Fixed answers to the 5 demo questions, in English and Hindi, so the bot works on WhatsApp
without Claude API credits. Turn this on with FAQ_MODE=true in .env.

The answers are written from the CM GRIDS Design Manual utility pages (data/visual_notes.json,
Design Manual PDF p.133-138). PAGES lists the manual pages the bot sends as images with each answer.

Language: a message in Hindi (Devanagari) gets a Hindi reply, one in English or Hinglish gets an
English reply. A bare number keeps the sender's last language. "hindi" / "हिंदी" and
"english" / "इंग्लिश" switch it.

Flow: a greeting ("hi") gets the JUSP welcome and a language choice (1 = English, 2 = Hindi);
the reply to that gets the menu of 5 questions in the chosen language.
"""
import re

QUESTIONS = {
    "en": [
        "Footpath ke neeche kaunsi line property ki taraf aur kaunsi road ki taraf? Koi fix order hai?",
        "Kya saari utility footpath ke neeche hi daalni hai? Road ke neeche koi line allowed hai?",
        "Purani line road ke beech me hai aur chal rahi hai. Use footpath ke neeche shift karna compulsory hai?",
        "Utility dono side deni hai ya ek side bhi chalega? Kaunsi road pe kya rule hai?",
        "Telecom aur electrical cable ke beech kitni doori honi chahiye?",
    ],
    "hi": [
        "फुटपाथ के नीचे कौन सी लाइन प्रॉपर्टी की तरफ और कौन सी सड़क की तरफ? कोई तय क्रम है?",
        "क्या सारी यूटिलिटी फुटपाथ के नीचे ही डालनी है? सड़क के नीचे कोई लाइन अलाउड है?",
        "पुरानी लाइन सड़क के बीच में है और चल रही है। क्या उसे फुटपाथ के नीचे शिफ्ट करना ज़रूरी है?",
        "यूटिलिटी दोनों तरफ देनी है या एक तरफ भी चलेगा? किस सड़क पर क्या नियम है?",
        "टेलीकॉम और बिजली के केबल के बीच कितनी दूरी होनी चाहिए?",
    ],
}

ANSWERS = {
    "en": [
        "Under the footpath, the manual recommends this order (Design Manual, PDF p.133):\n"
        "- Property edge: water supply, gas and telecom\n"
        "- Middle: power and sewer, kept clear of tree roots\n"
        "- Travel-lane edge: storm water line\n"
        "This order is recommended, not a fixed rule. What is a must: every utility has to be laid "
        "so it avoids tree roots. Figure 6.2 shows the typical layout (PDF p.138).",

        "Yes, in principle. The manual's key principle is that all underground utilities (sewage, water "
        "supply, power, telecom, gas, surveillance, storm water) sit within the footpath on both sides of "
        "the travel lane (Design Manual, PDF p.133; Figure 6.1, PDF p.135). The storm water line goes at "
        "the edge of the travel lane; where a pipe-and-chamber system isn't possible, an RCC box drain goes "
        "there too, not towards the property (PDF p.134). These pages don't cover running lines under the "
        "carriageway, so for any exception, check with the Nagar Nigam or URIDA.",

        "The manual doesn't cover existing lines that are still working, and it doesn't say shifting them "
        "is compulsory. Its principle for the scheme is that utilities sit within the footpath "
        "(Design Manual, PDF p.133). Whether to shift a working line is a site decision, so please check "
        "with the Nagar Nigam or URIDA.",

        "Both sides is the standard: the manual places utilities within the footpath on both sides of the "
        "travel lane (Design Manual, PDF p.133; Figure 6.1, PDF p.135). The one road-type rule it gives is "
        "for storm water: pipe-and-chamber drains are recommended on both sides for wider roads, and on one "
        "side for collector and local roads (PDF p.134). Gas and surveillance lines are provided as each "
        "city needs, in coordination with the agency (PDF p.138).",

        "Keep 1-1.2 m between copper telecom cables and electrical cables (Design Manual, PDF p.137).\n"
        "Laying depths (PDF p.135): LT cable 0.6-1.0 m, HT cable 1.5-2.0 m, telecom buried directly "
        "0.6-1.0 m, telecom in ducts 1.0-2.0 m.",
    ],
    "hi": [
        "मैनुअल फुटपाथ के नीचे यह क्रम सुझाता है (डिज़ाइन मैनुअल, PDF पेज 133):\n"
        "- प्रॉपर्टी की तरफ: पानी की सप्लाई, गैस और टेलीकॉम\n"
        "- बीच में: बिजली और सीवर, पेड़ों की जड़ों से दूर\n"
        "- ट्रैवल लेन (सड़क) की तरफ: बरसाती पानी (स्टॉर्म वॉटर) की लाइन\n"
        "यह क्रम एक सुझाव है, तय नियम नहीं। लेकिन हर यूटिलिटी को पेड़ों की जड़ों से बचाकर डालना ज़रूरी है। "
        "चित्र 6.2 में आम लेआउट दिखाया गया है (PDF पेज 138)।",

        "हाँ, सिद्धांत रूप में। मैनुअल का मुख्य सिद्धांत है कि सभी भूमिगत यूटिलिटी (सीवर, पानी की सप्लाई, "
        "बिजली, टेलीकॉम, गैस, सर्विलांस, स्टॉर्म वॉटर) ट्रैवल लेन के दोनों तरफ फुटपाथ के अंदर रहें "
        "(डिज़ाइन मैनुअल, PDF पेज 133; चित्र 6.1, PDF पेज 135)। स्टॉर्म वॉटर लाइन ट्रैवल लेन के किनारे जाती है; "
        "जहाँ पाइप-और-चैंबर सिस्टम संभव न हो, वहाँ RCC बॉक्स ड्रेन भी वहीं बनती है, प्रॉपर्टी की तरफ नहीं "
        "(PDF पेज 134)। इन पेजों में सड़क (कैरिजवे) के नीचे लाइन डालने की बात नहीं है, इसलिए किसी भी "
        "अपवाद के लिए नगर निगम या URIDA से पुष्टि करें।",

        "मैनुअल में पहले से चल रही पुरानी लाइनों की बात नहीं है, और उन्हें शिफ्ट करना ज़रूरी है, ऐसा भी नहीं "
        "लिखा है। योजना का सिद्धांत यह है कि यूटिलिटी फुटपाथ के अंदर रहें (डिज़ाइन मैनुअल, PDF पेज 133)। "
        "चल रही लाइन को शिफ्ट करना है या नहीं, यह साइट पर तय होगा, इसलिए नगर निगम या URIDA से पुष्टि करें।",

        "दोनों तरफ देना ही मानक है: मैनुअल यूटिलिटी को ट्रैवल लेन के दोनों तरफ फुटपाथ के अंदर रखता है "
        "(डिज़ाइन मैनुअल, PDF पेज 133; चित्र 6.1, PDF पेज 135)। सड़क के प्रकार के हिसाब से एक ही नियम दिया "
        "गया है, स्टॉर्म वॉटर के लिए: चौड़ी सड़कों पर पाइप-और-चैंबर ड्रेन दोनों तरफ, और कलेक्टर व लोकल सड़कों "
        "पर एक तरफ (PDF पेज 134)। गैस और सर्विलांस लाइनें हर शहर की ज़रूरत के हिसाब से, संबंधित एजेंसी के "
        "साथ तालमेल करके दी जाती हैं (PDF पेज 138)।",

        "कॉपर टेलीकॉम केबल और बिजली के केबल के बीच 1-1.2 मीटर की दूरी रखें (डिज़ाइन मैनुअल, PDF पेज 137)।\n"
        "बिछाने की गहराई (PDF पेज 135): LT केबल 0.6-1.0 मी, HT केबल 1.5-2.0 मी, सीधे ज़मीन में टेलीकॉम "
        "0.6-1.0 मी, डक्ट में टेलीकॉम 1.0-2.0 मी।",
    ],
}

# Design Manual PDF pages sent as images after each answer, most useful first.
PAGES = [[133, 138], [133, 135], [133], [134, 135], [137, 135]]

# (strong keywords, weak keywords) per question, English/Hinglish and Hindi together.
# A strong hit scores 2, a weak hit 1; a question needs 2 to match.
KEYWORDS = [
    (["property", "order", "sequence", "kaunsi line", "konsi line", "kon si line", "kaun si line",
      "प्रॉपर्टी", "प्रोपर्टी", "क्रम", "कौन सी लाइन", "कौनसी लाइन", "किस तरफ"],
     ["taraf", "position", "placement", "arrangement", "तरफ", "ऑर्डर"]),
    (["road ke neeche", "road ke niche", "under the road", "under road", "carriageway",
      "saari utility", "sari utility", "all utilit",
      "सड़क के नीचे", "रोड के नीचे", "सारी यूटिलिटी", "सभी यूटिलिटी", "कैरिजवे"],
     ["allowed", "footpath ke neeche hi", "footpath ke niche hi", "अलाउड", "अनुमति", "फुटपाथ के नीचे ही"]),
    (["purani", "existing", "shift", "relocat", "पुरानी", "शिफ्ट", "मौजूदा"],
     ["old", "chal rahi", "compulsory", "zaroori", "jaruri", "working",
      "चल रही", "ज़रूरी", "अनिवार्य", "हटाना"]),
    (["dono side", "both side", "ek side", "one side", "dono taraf", "ek taraf",
      "दोनों तरफ", "एक तरफ", "दोनों साइड", "एक साइड"],
     ["kaunsi road", "konsi road", "road type", "side", "किस सड़क", "कौन सी सड़क", "सड़क के प्रकार", "साइड"]),
    (["telecom", "electric", "distance", "separation", "doori", "duri",
      "टेलीकॉम", "टेलिकॉम", "बिजली", "इलेक्ट्रिकल", "दूरी"],
     ["cable", "gap", "depth", "gehrai", "केबल", "गहराई", "गैप", "फासला"]),
]

# A greeting gets the JUSP welcome and the language choice; the 5 questions follow once a
# language is picked. "menu" / "help" skip the welcome and show the questions straight away.
GREETINGS = ["hi", "hii", "hello", "hey", "hlo", "namaste", "namaskar", "start",
             "नमस्ते", "नमस्कार", "हेलो", "हाय", "शुरू"]
MENU_WORDS = ["menu", "help", "मेनू", "मेन्यू", "मदद"]
TO_HINDI = ["hindi", "हिंदी", "हिन्दी"]
TO_ENGLISH = ["english", "इंग्लिश", "अंग्रेज़ी", "अंग्रेजी"]

DEVANAGARI = re.compile("[ऀ-ॿ]")
HINDI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _norm(text: str) -> str:
    """Lower-case, Hindi digits to 0-9, drop nukta and nasal marks (so ज़रूरी = जरूरी, दोनों = दोनो)
    and punctuation, and pad with spaces for whole-phrase matching."""
    t = text.lower().translate(HINDI_DIGITS)
    t = re.sub("[ँं़]", "", t)
    t = re.sub("[^a-z0-9ऀ-ॣ०-ॿ ]+", " ", t)  # keeps Devanagari, drops । and ॥
    return " " + re.sub(r"\s+", " ", t).strip() + " "


def _norm_set(words):
    return {_norm(w).strip() for w in words}


_KEYWORDS = [([_norm(k).strip() for k in strong], [_norm(k).strip() for k in weak])
             for strong, weak in KEYWORDS]
_GREETINGS, _MENU_WORDS = _norm_set(GREETINGS), _norm_set(MENU_WORDS)
_TO_HINDI, _TO_ENGLISH = _norm_set(TO_HINDI), _norm_set(TO_ENGLISH)

_LAST_LANG = {}  # sender -> "en" or "hi"; kept in memory, so it resets when the bot restarts
_AWAITING_LANG = set()  # senders who were just asked to pick a language (1 = English, 2 = Hindi)
_CHOSEN_LANG = {}  # sender -> language they picked themselves (welcome, "english", "hindi")


def welcome() -> str:
    """First reply to a greeting: the JUSP welcome and the language choice, in both languages."""
    return ("🙏 Welcome! JUSP welcomes you to the CM GRIDS Design Manual bot.\n"
            "JUSP आपका स्वागत करता है।\n\n"
            "Which language do you prefer?\n"
            "आप कौन सी भाषा पसंद करेंगे?\n\n"
            "1. English\n"
            "2. हिंदी (Hindi)\n\n"
            "Reply 1 or 2. / 1 या 2 भेजें।")


def menu(lang: str = "en", demo: bool = True) -> str:
    """The 5 questions. demo=False (Claude mode) drops the "(demo)" label."""
    if lang == "hi":
        lines = ["CM GRIDS डिज़ाइन मैनुअल बॉट" + (" (डेमो)" if demo else "") + "। सवाल का नंबर भेजें:"]
        lines += [f"{i}. {q}" for i, q in enumerate(QUESTIONS["hi"], 1)]
        lines += ["या अपना सवाल लिखें।", "For English, type 'english'."]
    else:
        lines = ["CM GRIDS Design Manual bot" + (" (demo)" if demo else "") + ". Reply with a number:"]
        lines += [f"{i}. {q}" for i, q in enumerate(QUESTIONS["en"], 1)]
        lines += ["Or type your question.", "हिंदी में जवाब के लिए 'हिंदी' लिखें।"]
    return "\n".join(lines)


def caption(page: int, lang: str = "en") -> str:
    """Caption for a Design Manual page sent as an image. The printed page number is one more
    than the PDF page throughout the manual (PDF p.133 is printed p.134)."""
    if lang == "hi":
        return f"CM GRIDS डिज़ाइन मैनुअल, PDF पेज {page} (छपा पेज {page + 1})"
    return f"CM GRIDS Design Manual, PDF page {page} (printed page {page + 1})"


def match(text: str):
    """Index of the best-matching demo question, or None if nothing matches well."""
    t = _norm(text)
    scores = [sum(2 for k in strong if k in t) + sum(1 for k in weak if k in t)
              for strong, weak in _KEYWORDS]
    best = max(range(len(scores)), key=lambda i: scores[i])
    return best if scores[best] >= 2 else None


def language(text: str, user=None) -> str:
    """Hindi for Devanagari text, English for Latin text, else the sender's last language."""
    if DEVANAGARI.search(text):
        return "hi"
    if re.search("[A-Za-z]", text):
        return "en"
    return _LAST_LANG.get(user, "en")


def _answer(i: int, lang: str) -> str:
    label = "प्रश्न" if lang == "hi" else "Q"
    sep = " " if lang == "hi" else ""
    return f"{label}{sep}{i + 1}. {QUESTIONS[lang][i]}\n\n{ANSWERS[lang][i]}"


def _manual_page(found: str):
    """Design Manual page number from a search result header such as [design_manual | PDF p.100]."""
    m = re.search(r"\[design_manual \| PDF p\.(\d+)\]", found)
    return int(m.group(1)) if m else None


def preamble(text: str, user=None, demo: bool = True):
    """The welcome, language choice and menu steps, shared by FAQ mode and Claude mode.
    Returns (reply text, [], language) when the message is one of those steps, else None."""
    t = (text or "").strip()
    n = _norm(t).strip()
    awaiting = user in _AWAITING_LANG
    _AWAITING_LANG.discard(user)
    for lang, words, choice in (("hi", _TO_HINDI, "2"), ("en", _TO_ENGLISH, "1")):
        if n in words or (awaiting and n == choice):
            _LAST_LANG[user] = _CHOSEN_LANG[user] = lang
            return menu(lang, demo), [], lang
    if not n or n in _GREETINGS:
        _AWAITING_LANG.add(user)
        return welcome(), [], _LAST_LANG.get(user, "en")
    if n in _MENU_WORDS:  # "मेनू" shows Hindi; "menu" keeps the language they picked
        lang = "hi" if DEVANAGARI.search(t) else _CHOSEN_LANG.get(user, "en")
        _LAST_LANG[user] = lang
        return menu(lang, demo), [], lang
    return None


def pick(text: str):
    """Index of the menu question for a bare number 1-5 (Hindi digits too), else None."""
    n = _norm(text or "").strip()
    return int(n) - 1 if n.isdigit() and 1 <= int(n) <= len(QUESTIONS["en"]) else None


def chosen_language(user=None):
    """The language the sender picked themselves, or None if they never picked one."""
    return _CHOSEN_LANG.get(user)


def last_language(user=None) -> str:
    return _LAST_LANG.get(user, "en")


def respond(text: str, search=None, user=None):
    """Reply to one message: returns (reply text, Design Manual pages to send as images, language).
    `search(text)` returns the closest manual passage, if available. `user` is the sender's
    number, used only to remember their language."""
    step = preamble(text, user)
    if step:
        return step
    t = (text or "").strip()
    lang = language(t, user)
    _LAST_LANG[user] = lang
    i = pick(t)
    if i is not None:
        return _answer(i, lang), PAGES[i], lang
    i = match(t)
    if i is not None:
        return _answer(i, lang), PAGES[i], lang
    found = ""
    # The manual's search index is English, so only search when the message has English words.
    if search and re.search("[A-Za-z]{3,}", t):
        try:
            found = (search(t) or "").strip()
        except Exception:
            found = ""
        if found.startswith("No matching passages"):
            found = ""
    page = _manual_page(found)
    if found and lang == "hi":
        return ("यह डेमो 5 तय सवालों के जवाब देता है। मैनुअल में सबसे मिलता-जुलता हिस्सा (अंग्रेज़ी में):\n\n"
                f"{found[:700]}\n\n5 सवाल देखने के लिए 'मेनू' लिखें।"), [page] if page else [], lang
    if found:
        return ("This demo answers 5 set questions. The closest text in the manual is:\n\n"
                f"{found[:700]}\n\nReply 'menu' to see the 5 questions."), [page] if page else [], lang
    if lang == "hi":
        return "यह डेमो 5 तय सवालों के जवाब देता है।\n\n" + menu("hi"), [], lang
    return "This demo answers 5 set questions.\n\n" + menu("en"), [], lang


def reply(text: str, search=None, user=None) -> str:
    """Reply text only (kept for the terminal mode and older tests)."""
    return respond(text, search=search, user=user)[0]
