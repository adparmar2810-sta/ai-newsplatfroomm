# app/region_detector.py

INDIAN_REGIONS = {
    "Andhra Pradesh": [
        "andhra pradesh","amaravati","vijayawada","visakhapatnam","vizag","tirupati","guntur","nellore"
    ],
    "Arunachal Pradesh": [
        "arunachal","itanagar","tawang","pasighat"
    ],
    "Assam": [
        "assam","guwahati","dibrugarh","jorhat","silchar","tezpur"
    ],
    "Bihar": [
        "bihar","patna","gaya","muzaffarpur","bhagalpur"
    ],
    "Chhattisgarh": [
        "chhattisgarh","raipur","bilaspur","durg","korba"
    ],
    "Goa": [
        "goa","panaji","margao","vasco"
    ],
    "Gujarat": [
        "gujarat","ahmedabad","surat","vadodara","rajkot","gandhinagar","bhavnagar","jamnagar","anand"
    ],
    "Haryana": [
        "haryana","gurugram","gurgaon","faridabad","hisar","rohtak","panipat"
    ],
    "Himachal Pradesh": [
        "himachal","shimla","manali","dharamshala","solan"
    ],
    "Jharkhand": [
        "jharkhand","ranchi","jamshedpur","dhanbad","bokaro"
    ],
    "Karnataka": [
        "karnataka","bengaluru","bangalore","mysuru","mysore","hubli","mangalore","belagavi"
    ],
    "Kerala": [
        "kerala","kochi","ernakulam","trivandrum","thiruvananthapuram","kozhikode","kannur"
    ],
    "Madhya Pradesh": [
        "madhya pradesh","bhopal","indore","gwalior","jabalpur","ujjain"
    ],
    "Maharashtra": [
        "maharashtra","mumbai","pune","nagpur","nashik","thane","aurangabad"
    ],
    "Manipur": [
        "manipur","imphal"
    ],
    "Meghalaya": [
        "meghalaya","shillong"
    ],
    "Mizoram": [
        "mizoram","aizawl"
    ],
    "Nagaland": [
        "nagaland","kohima","dimapur"
    ],
    "Odisha": [
        "odisha","orissa","bhubaneswar","cuttack","puri","rourkela"
    ],
    "Punjab": [
        "punjab","amritsar","ludhiana","jalandhar","patiala","mohali"
    ],
    "Rajasthan": [
        "rajasthan","jaipur","udaipur","jodhpur","kota","ajmer","bikaner"
    ],
    "Sikkim": [
        "sikkim","gangtok"
    ],
    "Tamil Nadu": [
        "tamil nadu","chennai","madurai","coimbatore","tiruchirappalli","salem","vellore"
    ],
    "Telangana": [
        "telangana","hyderabad","warangal","karimnagar","nizamabad"
    ],
    "Tripura": [
        "tripura","agartala"
    ],
    "Uttar Pradesh": [
        "uttar pradesh","lucknow","kanpur","agra","varanasi","prayagraj","meerut","ayodhya","noida"
    ],
    "Uttarakhand": [
        "uttarakhand","dehradun","haridwar","rishikesh","nainital"
    ],
    "West Bengal": [
        "west bengal","kolkata","howrah","siliguri","durgapur"
    ],
    "Delhi": [
        "delhi","new delhi","ncr"
    ],
    "Jammu & Kashmir": [
        "jammu","kashmir","srinagar"
    ],
    "Ladakh": [
        "ladakh","leh","kargil"
    ]
}


def detect_region(title, summary):
    text = f"{title} {summary}".lower()

    for region, keywords in INDIAN_REGIONS.items():
        for word in keywords:
            if word in text:
                return region

    # If article mentions India but no state
    if "india" in text or "indian" in text:
        return "India"

    return "World"