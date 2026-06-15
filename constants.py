# constants.py

# A complete mapping of every JoSAA city to its Indian State
CITY_TO_STATE = {
    "BHUBANESWAR": "Odisha", "BOMBAY": "Maharashtra", "MUMBAI": "Maharashtra", "MANDI": "Himachal Pradesh",
    "DELHI": "Delhi", "NEW DELHI": "Delhi", "INDORE": "Madhya Pradesh", "KHARAGPUR": "West Bengal",
    "HYDERABAD": "Telangana", "JODHPUR": "Rajasthan", "KANPUR": "Uttar Pradesh", "MADRAS": "Tamil Nadu",
    "CHENNAI": "Tamil Nadu", "GANDHINAGAR": "Gujarat", "PATNA": "Bihar", "ROORKEE": "Uttarakhand",
    "DHANBAD": "Jharkhand", "ROPAR": "Punjab", "VARANASI": "Uttar Pradesh", "GUWAHATI": "Assam",
    "BHILAI": "Chhattisgarh", "GOA": "Goa", "PALAKKAD": "Kerala", "TIRUPATI": "Andhra Pradesh",
    "JAMMU": "Jammu & Kashmir", "DHARWAD": "Karnataka", "JALANDHAR": "Punjab", "JAIPUR": "Rajasthan",
    "BHOPAL": "Madhya Pradesh", "ALLAHABAD": "Uttar Pradesh", "AGARTALA": "Tripura", "CALICUT": "Kerala",
    "DURGAPUR": "West Bengal", "HAMIRPUR": "Himachal Pradesh", "SURATHKAL": "Karnataka",
    "MEGHALAYA": "Meghalaya", "NAGALAND": "Nagaland", "PUDUCHERRY": "Puducherry", "RAIPUR": "Chhattisgarh",
    "SIKKIM": "Sikkim", "ARUNACHAL PRADESH": "Arunachal Pradesh", "JAMSHEDPUR": "Jharkhand",
    "KURUKSHETRA": "Haryana", "MANIPUR": "Manipur", "MIZORAM": "Mizoram", "ROURKELA": "Odisha",
    "SILCHAR": "Assam", "SRINAGAR": "Jammu & Kashmir", "TIRUCHIRAPPALLI": "Tamil Nadu",
    "UTTARAKHAND": "Uttarakhand", "WARANGAL": "Telangana", "SURAT": "Gujarat", "NAGPUR": "Maharashtra",
    "ANDHRA PRADESH": "Andhra Pradesh", "SHIBPUR": "West Bengal", "GWALIOR": "Madhya Pradesh",
    "KOTA": "Rajasthan", "KALYANI": "West Bengal", "SONEPAT": "Haryana", "UNA": "Himachal Pradesh",
    "SRI CITY": "Andhra Pradesh", "VADODARA": "Gujarat", "KANCHEEPURAM": "Tamil Nadu",
    "JABALPUR": "Madhya Pradesh", "LUCKNOW": "Uttar Pradesh", "KURNOOL": "Andhra Pradesh",
    "KOTTAYAM": "Kerala", "RANCHI": "Jharkhand", "PUNE": "Maharashtra", "BHAGALPUR": "Bihar",
    "RAICHUR": "Karnataka", "DIU": "Daman & Diu", "CHANDIGARH": "Chandigarh", "KOKRAJAR": "Assam",
    "MALDA": "West Bengal", "RAJASTHAN": "Rajasthan", "KUNDLI": "Haryana", "THANJAVUR": "Tamil Nadu",
    "NIRJULI-791109 (ITANAGAR)": "Arunachal Pradesh", "SALEM": "Tamil Nadu", "BILASPUR": "Chhattisgarh",
    "AJMER": "Rajasthan", "GORAKHPUR": "Uttar Pradesh", "AMETHI": "Uttar Pradesh", "KASHMIR": "Jammu & Kashmir"
}

# Accurate as of the recent academic cycles. 
# "Transit" implies they do not yet have a fully functioning, independent permanent campus with all hostels.
TRANSIT_CAMPUSES = [
    # Newer IITs still utilizing transit facilities or actively shifting
    "INDIAN INSTITUTE OF TECHNOLOGY GOA",
    
    # Newer NITs
    "NATIONAL INSTITUTE OF TECHNOLOGY SIKKIM", # Operating out of Ravangla transit campus
    "NATIONAL INSTITUTE OF TECHNOLOGY MIZORAM",
    "NATIONAL INSTITUTE OF TECHNOLOGY UTTARAKHAND", # Operating out of Srinagar Garhwal transit
    
    # Newer IIITs (This is where most transit campuses are)
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY(IIIT) KALYANI, WEST BENGAL",
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY(IIIT) KILOHRAD, SONEPAT, HARYANA",
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY, VADODARA INTERNATIONAL CAMPUS DIU (IIITVICD)",
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY, RAICHUR, KARNATAKA",
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY, AGARTALA",
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY SURAT",
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY BHOPAL",
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY (IIIT) RANCHI",
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY SENAPATI MANIPUR"
]