import requests

# 1. The "Fake" Student Order
student_data = {"student_rank": 4500, "institute_name": "NATIONAL INSTITUTE OF TECHNOLOGY, TIRUCHIRAPPALLI", "inst_type": "NIT", "branch_name": "COMPUTER SCIENCE AND ENGINEERING (4 YEARS, BACHELOR OF TECHNOLOGY)", "quota": "OS", "category": "OBC-NCL", "gender": "GENDER-NEUTRAL"}

# 2. Send the POST request to your local Flask server
response = requests.post("http://127.0.0.1:5000/predict", json=student_data)

# 3. Print the AI's answer
print(response.json())