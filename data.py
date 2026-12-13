"""Scheme knowledge base + questions + UI text (English & Hindi).
DEMO DATA: eligibility rules are simplified. Always verify on the official portal."""

from translations import TR, UI_EXTRA

def T(en, hi): return {"en": en, "hi": hi, **{l: TR[l].get(en, en) for l in TR}}

QUESTIONS = [
    {"key": "age", "type": "number", "text": T("What is your age?", "आपकी उम्र कितनी है?")},
    {"key": "gender", "type": "choice", "text": T("What is your gender?", "आपका लिंग क्या है?"),
     "options": [("male", T("Male", "पुरुष")), ("female", T("Female", "महिला")), ("other", T("Other", "अन्य"))]},
    {"key": "occupation", "type": "choice", "text": T("What do you do for a living?", "आप क्या काम करते हैं?"),
     "options": [("farmer", T("Farmer", "किसान")), ("student", T("Student", "विद्यार्थी")),
                 ("worker", T("Daily-wage worker", "मज़दूर")), ("business", T("Small business", "व्यापारी")),
                 ("other", T("Other", "अन्य"))]},
    {"key": "income", "type": "number", "text": T("What is your family's yearly income (in ₹)?", "आपके परिवार की सालाना आय (₹ में) कितनी है?")},
    {"key": "category", "type": "choice", "text": T("Which category do you belong to?", "आप किस वर्ग से हैं?"),
     "options": [("general", T("General", "सामान्य")), ("obc", T("OBC", "ओबीसी")),
                 ("sc", T("SC", "अनुसूचित जाति (SC)")), ("st", T("ST", "अनुसूचित जनजाति (ST)"))]},
    {"key": "has_house", "type": "choice", "text": T("Does your family own a pucca house?", "क्या आपके परिवार के पास पक्का घर है?"),
     "options": [("yes", T("Yes", "हाँ")), ("no", T("No", "नहीं"))]},
]

DOCS = {
    "aadhaar": T("Aadhaar card", "आधार कार्ड"),
    "bank": T("Bank passbook / account details", "बैंक पासबुक / खाता विवरण"),
    "mobile": T("Mobile number linked to Aadhaar", "आधार से जुड़ा मोबाइल नंबर"),
    "land": T("Land records (7/12, khatauni)", "भूमि रिकॉर्ड (7/12, खतौनी)"),
    "income": T("Income certificate (from tehsil/block office)", "आय प्रमाण पत्र (तहसील/ब्लॉक कार्यालय से)"),
    "caste": T("Caste certificate", "जाति प्रमाण पत्र"),
    "ration": T("Ration card", "राशन कार्ड"),
    "student": T("School/college ID and marksheet", "स्कूल/कॉलेज आईडी व मार्कशीट"),
    "photo": T("Passport-size photo", "पासपोर्ट साइज़ फोटो"),
    "biz": T("Business plan / ID proof", "व्यवसाय योजना / पहचान प्रमाण"),
    "address": T("Address proof", "पता प्रमाण"),
}

def R(f, op, v): return {"f": f, "op": op, "v": v}
def ANY(*rs): return {"any": list(rs)}   # OR: true if any alternative is true

SCHEMES = [
    {"id": "pmkisan", "link": "https://pmkisan.gov.in", "rules": [R("occupation", "eq", "farmer")],
     "docs": ["aadhaar", "land", "bank", "mobile"],
     "name": T("PM-KISAN Samman Nidhi", "पीएम-किसान सम्मान निधि"),
     "benefit": T("₹6,000 per year in 3 instalments, paid directly to your bank account.", "₹6,000 प्रति वर्ष, 3 किस्तों में सीधे बैंक खाते में।"),
     "who": T("Farmer families", "किसान परिवार")},
    {"id": "pmjay", "link": "https://pmjay.gov.in", "rules": [ANY(R("income", "lte", 300000), R("age", "gte", 70))],
     "docs": ["aadhaar", "ration", "income", "mobile"],
     "name": T("Ayushman Bharat PM-JAY", "आयुष्मान भारत पीएम-जय"),
     "benefit": T("Health cover up to ₹5 lakh per family per year at empanelled hospitals.", "सूचीबद्ध अस्पतालों में प्रति परिवार प्रति वर्ष ₹5 लाख तक का स्वास्थ्य बीमा।"),
     "who": T("Low-income families (demo rule: income up to ₹3 lakh), or anyone aged 70+", "कम आय वाले परिवार (डेमो नियम: आय ₹3 लाख तक), या 70+ आयु के सभी")},
    {"id": "pmay", "link": "https://pmaymis.gov.in", "rules": [R("has_house", "eq", "no"), R("income", "lte", 600000)],
     "docs": ["aadhaar", "income", "bank", "address", "photo"],
     "name": T("PM Awas Yojana", "प्रधानमंत्री आवास योजना"),
     "benefit": T("Financial help to build or buy a pucca house.", "पक्का घर बनाने या खरीदने के लिए आर्थिक सहायता।"),
     "who": T("Families without a pucca house, income up to ₹6 lakh", "बिना पक्के घर वाले परिवार, आय ₹6 लाख तक")},
    {"id": "nsp", "link": "https://scholarships.gov.in",
     "rules": [R("occupation", "eq", "student"), R("category", "in", ["sc", "st", "obc"]), R("income", "lte", 250000)],
     "docs": ["aadhaar", "student", "caste", "income", "bank", "photo"],
     "name": T("Post-Matric Scholarship (NSP)", "पोस्ट-मैट्रिक छात्रवृत्ति (एनएसपी)"),
     "benefit": T("Scholarship to cover course fees and maintenance.", "कोर्स फीस और रखरखाव के लिए छात्रवृत्ति।"),
     "who": T("Students from SC/ST/OBC, income up to ₹2.5 lakh", "SC/ST/OBC विद्यार्थी, आय ₹2.5 लाख तक")},
    {"id": "apy", "link": "https://www.jansuraksha.gov.in", "rules": [R("age", "gte", 18), R("age", "lte", 40)],
     "docs": ["aadhaar", "bank", "mobile"],
     "name": T("Atal Pension Yojana", "अटल पेंशन योजना"),
     "benefit": T("Guaranteed monthly pension of ₹1,000–5,000 after age 60.", "60 वर्ष के बाद ₹1,000–5,000 मासिक गारंटीड पेंशन।"),
     "who": T("Age 18–40 with a bank account", "18–40 वर्ष की आयु, बैंक खाता आवश्यक")},
    {"id": "mudra", "link": "https://www.mudra.org.in", "rules": [R("occupation", "eq", "business"), R("age", "gte", 18)],
     "docs": ["aadhaar", "biz", "address", "bank", "photo"],
     "name": T("PM Mudra Yojana", "प्रधानमंत्री मुद्रा योजना"),
     "benefit": T("Collateral-free loans up to ₹10 lakh for small businesses.", "छोटे व्यवसायों के लिए ₹10 लाख तक बिना गारंटी ऋण।"),
     "who": T("Small business owners", "छोटे व्यवसायी")},
    {"id": "pmuy", "link": "https://www.pmuy.gov.in", "rules": [R("gender", "eq", "female"), R("income", "lte", 300000)],
     "docs": ["aadhaar", "ration", "bank", "address"],
     "name": T("PM Ujjwala Yojana", "प्रधानमंत्री उज्ज्वला योजना"),
     "benefit": T("Free LPG connection for women from poor households.", "गरीब परिवारों की महिलाओं को मुफ़्त एलपीजी कनेक्शन।"),
     "who": T("Women, income up to ₹3 lakh (demo rule)", "महिलाएँ, आय ₹3 लाख तक (डेमो नियम)")},
    {"id": "shramyogi", "link": "https://maandhan.in",
     "rules": [R("occupation", "eq", "worker"), R("age", "gte", 18), R("age", "lte", 40), R("income", "lte", 180000)],
     "docs": ["aadhaar", "bank", "mobile"],
     "name": T("PM Shram Yogi Maan-dhan", "पीएम श्रम योगी मान-धन"),
     "benefit": T("₹3,000 monthly pension after age 60 for unorganised workers.", "असंगठित मज़दूरों के लिए 60 वर्ष के बाद ₹3,000 मासिक पेंशन।"),
     "who": T("Unorganised workers, age 18–40, income up to ₹1.8 lakh", "असंगठित मज़दूर, 18–40 वर्ष, आय ₹1.8 लाख तक")},
]

UI = {
    "en": {"title": "Scheme Mitra", "hello": "Namaste! I will ask a few quick questions to find government schemes for you.",
           "skip": "Skip / Don't know", "send": "Send", "yes": "Likely eligible", "maybe": "May be eligible",
           "docs": "Documents needed", "steps": "How to apply", "apply": "Apply on official site",
           "none": "No matching schemes found. Please visit your nearest CSC or district office.",
           "done": "Here are the schemes for you:", "nomic": "Voice input is not supported. Use Chrome or Edge.",
           "retry": "Sorry, I did not catch that. Please tap an option or try again.", "restart": "Start over",
           "speak": "Read aloud", "placeholder": "Type a number",
           "disclaimer": "Demo data, simplified rules. Always confirm on the official portal.",
           "steps_list": ["Open the official website using the button below.", "Register with Aadhaar and mobile OTP.",
                          "Fill the form and upload the documents listed above.", "Submit and save your reference number."]},
    "hi": {"title": "योजना मित्र", "hello": "नमस्ते! मैं कुछ सवाल पूछकर आपके लिए सरकारी योजनाएँ खोजूँगा।",
           "skip": "छोड़ें / पता नहीं", "send": "भेजें", "yes": "संभवतः पात्र", "maybe": "शायद पात्र",
           "docs": "ज़रूरी दस्तावेज़", "steps": "आवेदन कैसे करें", "apply": "आधिकारिक साइट पर आवेदन करें",
           "none": "कोई योजना नहीं मिली। कृपया नज़दीकी CSC या जिला कार्यालय जाएँ।",
           "done": "आपके लिए ये योजनाएँ हैं:", "nomic": "वॉइस इनपुट समर्थित नहीं है। Chrome या Edge उपयोग करें।",
           "retry": "माफ़ कीजिए, समझ नहीं आया। कृपया विकल्प चुनें या फिर बोलें।", "restart": "फिर से शुरू करें",
           "speak": "सुनें", "placeholder": "संख्या लिखें",
           "disclaimer": "डेमो डेटा, सरल नियम। आवेदन से पहले आधिकारिक पोर्टल पर पुष्टि करें।",
           "steps_list": ["नीचे दिए बटन से आधिकारिक वेबसाइट खोलें।", "आधार और मोबाइल OTP से पंजीकरण करें।",
                          "फ़ॉर्म भरें और ऊपर सूचीबद्ध दस्तावेज़ अपलोड करें।", "जमा करें और रेफ़रेंस नंबर सुरक्षित रखें।"]},
}

UI.update(UI_EXTRA)
UI["en"]["chat_ph"] = "Type or tap the mic in your language"
UI["hi"]["chat_ph"] = "यहाँ लिखें या माइक दबाकर बोलें"

from translations import UI2
for _l, _d in UI2.items():
    UI[_l].update(_d)
