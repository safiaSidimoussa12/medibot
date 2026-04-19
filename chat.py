import random
import nltk
from nltk.stem.porter import PorterStemmer
import numpy as np
import json
from datetime import datetime
import random
import re


# Make sure NLTK data is downloaded
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

# Initialize stemmer
stemmer = PorterStemmer()

# Store user states to track conversation flow
user_states = {}
message_history = {}  # Simple in-memory message history instead of database

# Medical conditions and questions
medical_checkup_flow = {
    "Fever": [
        {"question": "What is your current temperature?", "tag": "fever_temp", "type": "options", 
         "options": ["Below 37°C (98.6°F)", "37-38°C (98.6-100.4°F)", "38-39°C (100.4-102.2°F)", "Above 39°C (102.2°F)"]},
        {"question": "How long have you had the fever?", "tag": "fever_duration", "type": "options", 
         "options": ["Less than 24 hours", "1-2 days", "3-5 days", "More than 5 days"]},
        {"question": "Do you have any of these accompanying symptoms?", "tag": "fever_symptoms", "type": "checkboxes", 
         "options": ["Muscle aches", "Chills", "Headache", "Fatigue", "Sore throat", "None of these"]},
        {"question": "Have you taken any medication for the fever?", "tag": "fever_medication", "type": "options", 
         "options": ["Yes, and it helped", "Yes, but it didn't help", "No, I haven't taken anything"]},
        {"question": "Are you experiencing any other symptoms?", "tag": "fever_other", "type": "text"}
    ],
    "Diabetes": [
        {"question": "How would you describe your thirst levels recently?", "tag": "diabetes_thirst", "type": "options", 
         "options": ["Normal", "Somewhat increased", "Significantly increased", "Extreme thirst"]},
        {"question": "How often do you urinate?", "tag": "diabetes_urination", "type": "options", 
         "options": ["Normal frequency", "Slightly more than usual", "Much more frequently", "Getting up multiple times at night"]},
        {"question": "Rate your energy levels recently:", "tag": "diabetes_fatigue", "type": "options", 
         "options": ["Normal energy", "Slightly tired", "Very fatigued", "Extreme exhaustion"]},
        {"question": "Have you noticed any unexplained weight changes?", "tag": "diabetes_weight", "type": "options", 
         "options": ["No change", "Slight weight loss", "Significant weight loss", "Weight gain"]},
        {"question": "Do you have a family history of diabetes?", "tag": "diabetes_history", "type": "options", 
         "options": ["No", "Yes, distant relatives", "Yes, immediate family"]}
    ],
    "Headache": [
        {"question": "How would you rate your headache pain?", "tag": "headache_severity", "type": "options", 
         "options": ["Mild", "Moderate", "Severe", "Worst pain ever experienced"]},
        {"question": "Where is the pain located?", "tag": "headache_location", "type": "checkboxes", 
         "options": ["Front of head", "Back of head", "One side only", "Both sides", "Behind the eyes", "Whole head"]},
        {"question": "Do you have any of these accompanying symptoms?", "tag": "headache_symptoms", "type": "checkboxes", 
         "options": ["Nausea", "Vomiting", "Sensitivity to light", "Sensitivity to sound", "Dizziness", "None of these"]},
        {"question": "Does the pain worsen with any of these activities?", "tag": "headache_triggers", "type": "checkboxes", 
         "options": ["Physical activity", "Bending over", "Coughing", "Bright lights", "Loud sounds", "None of these"]},
        {"question": "How long have you had this headache?", "tag": "headache_duration", "type": "options", 
         "options": ["Less than 4 hours", "4-24 hours", "1-3 days", "More than 3 days"]}
    ],
    "Covid-19": [
        {"question": "Have you experienced any changes in your sense of taste or smell?", "tag": "covid_taste", "type": "options", 
         "options": ["No change", "Slight reduction", "Significant reduction", "Complete loss"]},
        {"question": "How would you describe your cough, if any?", "tag": "covid_cough", "type": "options", 
         "options": ["No cough", "Mild, occasional cough", "Frequent cough", "Severe, persistent cough"]},
        {"question": "Are you experiencing any breathing difficulties?", "tag": "covid_breathing", "type": "options", 
         "options": ["No difficulty", "Slight shortness of breath", "Moderate difficulty", "Severe difficulty"]},
        {"question": "What is your temperature?", "tag": "covid_fever", "type": "options", 
         "options": ["Normal", "Slightly elevated", "Definite fever", "High fever"]},
        {"question": "Have you been in contact with anyone who tested positive for COVID-19?", "tag": "covid_exposure", "type": "options", 
         "options": ["No known contact", "Possible indirect contact", "Direct contact", "Household member tested positive"]}
    ],
     "Asthma": [
        {"question": "How often do you experience shortness of breath?", "tag": "asthma_breath_shortness", "type": "options",
         "options": ["Never", "Sometimes", "Often", "Always"]},
        {"question": "Do you use an inhaler?", "tag": "asthma_inhaler_use", "type": "options",
         "options": ["Yes", "No"]},
        {"question": "Do you experience wheezing?", "tag": "asthma_wheezing", "type": "options",
         "options": ["Yes", "No"]},
        {"question": "How severe is your asthma?", "tag": "asthma_severity", "type": "options",
         "options": ["Mild", "Moderate", "Severe"]},
        {"question": "Any recent asthma attacks?", "tag": "asthma_attacks", "type": "options",
         "options": ["Yes", "No"]}
    ],

 "Flu": [
        {
        "question": "Do you have a fever?",
        "tag": "flu_fever",
        "type": "options",
        "options": [
            "No fever",
            "Low-grade fever (37-38°C)",
            "Moderate fever (38-39°C)",
            "High fever (above 39°C)"
        ]
    },
    {
        "question": "How severe are your body aches?",
        "tag": "flu_body_aches",
        "type": "options",
        "options": [
            "None",
            "Mild",
            "Moderate",
            "Severe"
        ]
    },
    {
        "question": "What type of cough do you have?",
        "tag": "flu_cough",
        "type": "options",
        "options": [
            "No cough",
            "Dry cough",
            "Wet cough",
            "Occasional cough"
        ]
    },
    {
        "question": "Are you feeling fatigued?",
        "tag": "flu_fatigue",
        "type": "options",
        "options": [
            "No fatigue",
            "Mild fatigue",
            "Moderate fatigue",
            "Severe fatigue"
        ]
    },
    {
        "question": "Do you have a sore throat?",
        "tag": "flu_sore_throat",
        "type": "options",
        "options": [
            "No sore throat",
            "Mild sore throat",
            "Moderate sore throat",
            "Severe sore throat"
        ]
    },
    {
        "question": "Do you have any nasal congestion or runny nose?",
        "tag": "flu_nasal",
        "type": "options",
        "options": [
            "No congestion",
            "Mild congestion",
            "Moderate congestion",
            "Severe congestion"
        ]
    }
    ],

}

# Advice templates for medical conditions
advice_templates = {
    "Fever": "Based on your answers about your fever ({symptoms}):<br><br>{advice}",
    "Diabetes": "Based on your answers about diabetes symptoms ({symptoms}):<br><br>{advice}",
    "Headache": "Based on your headache symptoms ({symptoms}):<br><br>{advice}",
    "Covid-19": "Based on your Covid-19 symptoms ({symptoms}):<br><br>{advice}",
    "Asthma": "Based on your asthma symptoms ({symptoms}):<br><br>{advice}",
    "Flu": "Based on your flu symptoms ({symptoms}):<br><br>{advice}",

}





# Add this dictionary at the top of the file with other constants
doctor_suggestions = {
    "Fever": [
        {"name": "Dr. Ahmed Benali", "specialty": "General Practitioner", "location": "Algiers", "contact": "Clinic: 021 23 45 67"},
        {"name": "Dr. Fatima Zohra", "specialty": "Internal Medicine", "location": "Oran", "contact": "Hospital: 041 56 78 90"}
    ],
    "Diabetes": [
        {"name": "Dr. Karim Bouzid", "specialty": "Endocrinologist", "location": "Algiers", "contact": "Clinic: 021 34 56 78"},
        {"name": "Dr. Leila Mansouri", "specialty": "Diabetologist", "location": "Constantine", "contact": "Hospital: 031 45 67 89"}
    ],
    "Headache": [
        {"name": "Dr. Samir Touati", "specialty": "Neurologist", "location": "Algiers", "contact": "Clinic: 021 67 89 01"},
        {"name": "Dr. Yasmina Khelifi", "specialty": "Neurologist", "location": "Annaba", "contact": "Hospital: 038 23 45 67"}
    ],
    "Covid-19": [
        {"name": "Dr. Mohamed Saadi", "specialty": "Pulmonologist", "location": "Algiers", "contact": "Hospital: 021 78 90 12"},
        {"name": "Dr. Salima Bouchama", "specialty": "Infectious Disease", "location": "Oran", "contact": "Clinic: 041 34 56 78"}
    ],
    "Asthma": [
        {"name": "Dr. Nabil Cherif", "specialty": "Pulmonologist", "location": "Algiers", "contact": "Clinic: 021 45 67 89"},
        {"name": "Dr. Amel Bensaid", "specialty": "Allergist", "location": "Tlemcen", "contact": "Hospital: 043 56 78 90"}
    ],
    "Flu": [
        {"name": "Dr. Hassan Boukherroub", "specialty": "General Practitioner", "location": "Algiers", "contact": "Clinic: 021 56 78 90"},
        {"name": "Dr. Soraya Mekki", "specialty": "Family Medicine", "location": "Blida", "contact": "Hospital: 025 34 56 78"}
    ]
}

def tokenize(sentence):
    """
    Split sentence into array of words/tokens
    A token can be a word or punctuation character, or number
    """
    return nltk.word_tokenize(sentence)

def stem(word):
    """
    Stemming = find the root form of the word
    examples:
    words = ["organize", "organizes", "organizing"]
    words = [stem(w) for w in words]
    -> ["organ", "organ", "organ"]
    """
    return stemmer.stem(word.lower())

def get_symptoms_text(condition, answers):
    """
    Format symptoms based on the answers provided for a specific condition
    """
    symptoms = []
    questions = medical_checkup_flow[condition]
    
    for q in questions:
        tag = q["tag"]
        
        if tag not in answers:
            continue
            
        answer = answers[tag]
        
        # Handle different types of questions and answers
        if tag == "fever_temp":
            if "38-39" in answer or "Above 39" in answer:
                symptoms.append(f"high temperature ({answer})")
            elif "37-38" in answer:
                symptoms.append(f"mild fever ({answer})")
                
        elif tag == "fever_duration":
            if "3-5 days" in answer or "More than 5 days" in answer:
                symptoms.append(f"prolonged fever ({answer})")
            else:
                symptoms.append(f"recent fever onset ({answer})")
                
        elif tag == "fever_symptoms":
            if answer and answer != "None of these":
                if isinstance(answer, list):
                    if len(answer) > 0:
                        symptoms.append(f"accompanying symptoms: {', '.join(answer)}")
                else:
                    symptoms.append(f"accompanying symptom: {answer}")
                    
        elif tag == "fever_medication":
            if "didn't help" in answer:
                symptoms.append("fever resistant to medication")
                
        elif tag == "fever_other" and answer and answer.strip():
            symptoms.append(f"additional symptoms: {answer}")
            
        # Diabetes questions
        elif tag == "diabetes_thirst":
            if "Significantly increased" in answer or "Extreme thirst" in answer:
                symptoms.append("excessive thirst")
            elif "Somewhat increased" in answer:
                symptoms.append("increased thirst")
                
        elif tag == "diabetes_urination":
            if "Much more frequently" in answer or "Getting up multiple times" in answer:
                symptoms.append("frequent urination")
            elif "Slightly more than usual" in answer:
                symptoms.append("somewhat increased urination")
                
        elif tag == "diabetes_fatigue":
            if "Very fatigued" in answer or "Extreme exhaustion" in answer:
                symptoms.append("unusual fatigue")
            elif "Slightly tired" in answer:
                symptoms.append("mild fatigue")
                
        elif tag == "diabetes_weight":
            if "Significant weight loss" in answer:
                symptoms.append("unexplained weight loss")
            elif "Weight gain" in answer:
                symptoms.append("weight gain")
                
        elif tag == "diabetes_history":
            if "Yes, immediate family" in answer:
                symptoms.append("family history of diabetes")
            
        # Headache questions
        elif tag == "headache_severity":
            if "Severe" in answer or "Worst pain" in answer:
                symptoms.append("severe headache pain")
            elif "Moderate" in answer:
                symptoms.append("moderate headache pain")
                
        elif tag == "headache_location":
            if answer and isinstance(answer, list) and len(answer) > 0:
                pain_location = ", ".join(answer)
                symptoms.append(f"pain located in {pain_location}")
                
        elif tag == "headache_symptoms":
            if answer and isinstance(answer, list):
                if "Nausea" in answer or "Vomiting" in answer:
                    symptoms.append("nausea/vomiting")
                if "Sensitivity to light" in answer:
                    symptoms.append("light sensitivity")
                if "Sensitivity to sound" in answer:
                    symptoms.append("sound sensitivity")
                if "Dizziness" in answer:
                    symptoms.append("dizziness")
                    
        elif tag == "headache_triggers":
            if answer and isinstance(answer, list):
                if "Bending over" in answer:
                    symptoms.append("pain worsens with movement")
                if any(trigger in answer for trigger in ["Physical activity", "Coughing"]):
                    symptoms.append("pain worsens with exertion")
                if any(trigger in answer for trigger in ["Bright lights", "Loud sounds"]):
                    symptoms.append("sensory triggers")
                    
        elif tag == "headache_duration":
            if "1-3 days" in answer or "More than 3 days" in answer:
                symptoms.append(f"extended headache duration ({answer})")
                
        # Covid-19 questions
        elif tag == "covid_taste":
            if "Significant reduction" in answer or "Complete loss" in answer:
                symptoms.append("loss of taste/smell")
            elif "Slight reduction" in answer:
                symptoms.append("reduced sense of taste/smell")
                
        elif tag == "covid_cough":
            if "Frequent cough" in answer or "Severe, persistent cough" in answer:
                symptoms.append("persistent cough")
            elif "Mild, occasional cough" in answer:
                symptoms.append("mild cough")
                
        elif tag == "covid_breathing":
            if "Moderate difficulty" in answer or "Severe difficulty" in answer:
                symptoms.append("breathing difficulty")
            elif "Slight shortness of breath" in answer:
                symptoms.append("mild shortness of breath")
                
        elif tag == "covid_fever":
            if "Definite fever" in answer or "High fever" in answer:
                symptoms.append("fever")
            elif "Slightly elevated" in answer:
                symptoms.append("mild fever")
                
        elif tag == "covid_exposure":
            if "Direct contact" in answer or "Household member" in answer:
                symptoms.append("direct COVID-19 exposure")
            elif "Possible indirect contact" in answer:
                symptoms.append("possible COVID-19 exposure")


     # Asthma questions
        elif tag == "asthma_breath_shortness":
            if "Often" in answer or "Always" in answer:
                symptoms.append("frequent shortness of breath")
            elif "Sometimes" in answer:
                symptoms.append("occasional shortness of breath")

        elif tag == "asthma_inhaler_use":
            if answer == "Yes":
                symptoms.append("uses an inhaler")

        elif tag == "asthma_wheezing":
            if answer == "Yes":
                symptoms.append("wheezing sounds")

        elif tag == "asthma_severity":
            symptoms.append(f"asthma severity: {answer.lower()}")

        elif tag == "asthma_attacks":
            if answer == "Yes":
                symptoms.append("recent asthma attacks")
        # Flu questions
        elif tag == "flu_fever":
            if "Low-grade" in answer:
                symptoms.append("low-grade fever")
            elif "Moderate" in answer:
                symptoms.append("moderate fever")
            elif "High" in answer:
                symptoms.append("high fever")
        
        elif tag == "flu_body_aches":
            if answer != "None":
                symptoms.append(f"{answer.lower()} body aches")

        elif tag == "flu_cough":
            if answer != "No cough":
                symptoms.append(answer.lower())

        elif tag == "flu_fatigue":
            if answer != "No fatigue":
                symptoms.append(f"{answer.lower()} fatigue")

        elif tag == "flu_sore_throat":
            if answer != "No sore throat":
                symptoms.append(f"{answer.lower()} sore throat")

        elif tag == "flu_nasal":
            if answer != "No congestion":
                symptoms.append(f"{answer.lower()} nasal congestion")

        
           
   

              # Handle no symptoms case
    if not symptoms:
        return "which don't seem to indicate a significant concern"
    
    # Format the list of symptoms
    if len(symptoms) == 1:
        return symptoms[0]
    elif len(symptoms) == 2:
        return f"{symptoms[0]} and {symptoms[1]}"
    else:
        return ", ".join(symptoms[:-1]) + f", and {symptoms[-1]}"

def generate_medical_advice(condition, answers):
    """
    Generate advice based on the medical condition and answers provided
    """
    # Get a formatted string of symptoms based on user answers
    symptoms_text = get_symptoms_text(condition, answers)
    
    # Generate advice based on the condition and answers
    advice = ""
    
    if condition == "Fever":
        # Assess severity based on temperature and duration
        high_temp = False
        prolonged = False
        has_symptoms = False
        resistant_to_meds = False
        
        if "fever_temp" in answers:
            if "38-39" in answers["fever_temp"] or "Above 39" in answers["fever_temp"]:
                high_temp = True
        
        if "fever_duration" in answers:
            if "3-5 days" in answers["fever_duration"] or "More than 5 days" in answers["fever_duration"]:
                prolonged = True
                
        if "fever_symptoms" in answers and answers["fever_symptoms"]:
            if isinstance(answers["fever_symptoms"], list) and len(answers["fever_symptoms"]) > 0 and "None of these" not in answers["fever_symptoms"]:
                has_symptoms = True
            elif not isinstance(answers["fever_symptoms"], list) and answers["fever_symptoms"] != "None of these":
                has_symptoms = True
        
        if "fever_medication" in answers and "didn't help" in answers["fever_medication"]:
            resistant_to_meds = True
            
        # Determine advice based on condition severity
        if high_temp and (prolonged or resistant_to_meds):
            advice = """• You should consider seeing a doctor promptly as your high, prolonged fever can indicate an underlying infection.<br>
• Stay hydrated with plenty of fluids - aim for at least 8-10 glasses of water daily.<br>
• Consider taking over-the-counter fever reducers like acetaminophen or ibuprofen following package instructions.<br>
• Apply a lukewarm compress to your forehead, neck, or armpits to help lower your temperature.<br>
• Watch for any worsening symptoms like confusion, severe headache, or difficulty breathing."""
        elif high_temp:
            advice = """• Monitor your temperature every 4-6 hours to track changes.<br>
• Get plenty of rest to help your body recover.<br>
• Stay hydrated with water, clear broths, or electrolyte drinks.<br>
• Consider taking over-the-counter fever reducers if needed, following package instructions.<br>
• If fever persists longer than 3 days or rises above 39.5°C (103°F), consult a healthcare professional."""
        elif prolonged:
            advice = """• Even though your temperature isn't very high, a persistent fever warrants medical attention.<br>
• Contact your healthcare provider, especially if you have other ongoing symptoms.<br>
• Continue to rest and stay hydrated during recovery.<br>
• Avoid strenuous activities until your temperature has been normal for at least 24 hours.<br>
• Monitor for any additional symptoms that may develop."""
        else:
            advice = """• Your fever appears to be mild, but still requires attention.<br>
• Take some rest to allow your body to recover.<br>
• Stay hydrated with plenty of fluids.<br>
• Monitor your temperature regularly and watch for any increases.<br>
• If symptoms persist or worsen, consult a healthcare professional."""
    
    elif condition == "Diabetes":
        # Assess risk factors for diabetes
        high_risk = False
        moderate_risk = False
        has_family_history = False
        
        # Check for classic diabetes symptoms
        if ("diabetes_thirst" in answers and ("Significantly increased" in answers["diabetes_thirst"] or "Extreme thirst" in answers["diabetes_thirst"])) or \
           ("diabetes_urination" in answers and ("Much more frequently" in answers["diabetes_urination"] or "Getting up multiple times" in answers["diabetes_urination"])):
            high_risk = True
            
        # Check for secondary diabetes symptoms
        if ("diabetes_fatigue" in answers and ("Very fatigued" in answers["diabetes_fatigue"] or "Extreme exhaustion" in answers["diabetes_fatigue"])) or \
           ("diabetes_weight" in answers and "Significant weight loss" in answers["diabetes_weight"]):
            moderate_risk = True
            
        # Check for family history
        if "diabetes_history" in answers and "Yes, immediate family" in answers["diabetes_history"]:
            has_family_history = True
            
        # Determine advice based on risk factors
        if high_risk:
            advice = """• Your symptoms strongly suggest you should be tested for diabetes as soon as possible.<br>
• Contact your healthcare provider to schedule a fasting blood glucose test or HbA1c test.<br>
• Until you can see a doctor, try to reduce your consumption of sugary foods and drinks.<br>
• Stay well-hydrated with water rather than sugary beverages.<br>
• Keep track of your symptoms, noting when they occur and their severity to share with your doctor."""
        elif moderate_risk or has_family_history:
            advice = """• Your symptoms suggest you may have risk factors for diabetes.<br>
• Consider scheduling a routine check-up that includes blood glucose testing.<br>
• Try to maintain a balanced diet with limited sugar and simple carbohydrates.<br>
• Regular physical activity (aim for 30 minutes most days) can help regulate blood sugar.<br>
• If you have a family history of diabetes, annual screenings are recommended even without symptoms."""
        else:
            advice = """• Your symptoms don't strongly indicate diabetes, but monitoring your health is still important.<br>
• Maintain a balanced diet rich in vegetables, lean proteins, and whole grains.<br>
• Stay physically active with regular exercise.<br>
• If your symptoms persist or worsen, consult with a healthcare provider.<br>
• Consider a routine check-up that includes blood work to check your glucose levels."""
    
    elif condition == "Headache":
        # Assess headache severity and characteristics
        severe_pain = False
        migraine_indicators = False
        long_duration = False
        
        # Check for severe pain
        if "headache_severity" in answers and ("Severe" in answers["headache_severity"] or "Worst pain" in answers["headache_severity"]):
            severe_pain = True
            
        # Check for migraine indicators (one-sided, light/sound sensitivity, nausea)
        if ("headache_location" in answers and isinstance(answers["headache_location"], list) and "One side only" in answers["headache_location"]) or \
           ("headache_symptoms" in answers and isinstance(answers["headache_symptoms"], list) and 
            any(symptom in answers["headache_symptoms"] for symptom in ["Sensitivity to light", "Sensitivity to sound", "Nausea", "Vomiting"])):
            migraine_indicators = True
            
        # Check for long duration
        if "headache_duration" in answers and ("1-3 days" in answers["headache_duration"] or "More than 3 days" in answers["headache_duration"]):
            long_duration = True
            
        # Determine advice based on headache characteristics
        if severe_pain and (long_duration or migraine_indicators):
            advice = """• Your headache symptoms suggest you may be experiencing a severe migraine or another serious headache condition.<br>
• For immediate relief, rest in a quiet, dark room and apply a cold compress to your forehead.<br>
• Consider over-the-counter pain medications like ibuprofen or acetaminophen.<br>
• If this is a recurring issue, consult with a healthcare provider about prescription migraine medications.<br>
• Seek immediate medical attention if this is the worst headache of your life, began suddenly like a thunderclap, or is accompanied by fever, stiff neck, confusion, seizures, double vision, weakness, numbness, or difficulty speaking."""
        elif severe_pain:
            advice = """• Your headache appears to be significant and may require treatment.<br>
• Try over-the-counter pain relievers like acetaminophen, ibuprofen, or aspirin, following package instructions.<br>
• Rest in a quiet, darkened room and consider applying a cool compress to your forehead.<br>
• Stay hydrated and consider whether caffeine intake (too much or withdrawal) might be contributing.<br>
• If this level of pain is recurring or doesn't respond to home treatment, consult with a healthcare provider."""
        elif migraine_indicators:
            advice = """• Your symptoms suggest you may be experiencing a migraine headache.<br>
• Rest in a quiet, dark room and minimize screen time.<br>
• Apply cold or warm compresses to your head or neck, whichever provides more relief.<br>
• Take over-the-counter pain medications at the first sign of headache.<br>
• Consider keeping a headache diary to identify potential triggers (certain foods, stress, sleep changes, hormonal changes, etc.)."""
        else:
            advice = """• Your headache appears to be a tension-type or general headache.<br>
• Take breaks from screens and practice relaxation techniques.<br>
• Consider over-the-counter pain relievers if needed.<br>
• Maintain regular sleep and meal schedules.<br>
• Stay hydrated and consider whether environmental factors (like eye strain or poor posture) might be contributing."""
    
    elif condition == "Covid-19":
        # Assess COVID-19 risk factors
        severe_symptoms = False
        moderate_symptoms = False
        has_exposure = False
        has_taste_smell_changes = False
        
        # Check for severe symptoms
        if ("covid_breathing" in answers and "Severe difficulty" in answers["covid_breathing"]) or \
           ("covid_fever" in answers and "High fever" in answers["covid_fever"]):
            severe_symptoms = True
            
        # Check for moderate symptoms
        if ("covid_breathing" in answers and "Moderate difficulty" in answers["covid_breathing"]) or \
           ("covid_cough" in answers and "Frequent cough" in answers["covid_cough"] or "Severe, persistent cough" in answers["covid_cough"]) or \
           ("covid_fever" in answers and "Definite fever" in answers["covid_fever"]):
            moderate_symptoms = True
            
        # Check for exposure
        if "covid_exposure" in answers and ("Direct contact" in answers["covid_exposure"] or "Household member" in answers["covid_exposure"]):
            has_exposure = True
            
        # Check for taste/smell changes (a distinctive COVID symptom)
        if "covid_taste" in answers and ("Significant reduction" in answers["covid_taste"] or "Complete loss" in answers["covid_taste"]):
            has_taste_smell_changes = True
            
        # Determine advice based on symptoms and exposure
        if severe_symptoms:
            advice = """• Your symptoms are concerning and could indicate a severe case of COVID-19 or another serious respiratory condition.<br>
• You should seek medical attention promptly, especially if you're experiencing difficulty breathing.<br>
• Contact your healthcare provider or local COVID-19 hotline for guidance on testing and treatment.<br>
• Isolate yourself from others to prevent potential spread of infection.<br>
• Monitor your oxygen levels if you have access to a pulse oximeter, and seek emergency care if levels drop below 92% or if you experience severe shortness of breath."""
        elif moderate_symptoms or has_taste_smell_changes:
            advice = """• Your symptoms are consistent with COVID-19 and testing is recommended.<br>
• Contact your healthcare provider or local testing center to arrange for a COVID-19 test.<br>
• Isolate yourself from others, especially vulnerable individuals.<br>
• Rest, stay hydrated, and take over-the-counter medications like acetaminophen for fever if needed.<br>
• Monitor your symptoms closely, and seek immediate medical attention if you develop difficulty breathing, persistent chest pain, confusion, bluish lips, or face."""
        elif has_exposure:
            advice = """• Due to your exposure, you should monitor for symptoms and consider getting tested for COVID-19.<br>
• Follow local guidelines for quarantine after exposure to someone with COVID-19.<br>
• Even if you don't have symptoms, you may still be able to spread the virus if infected.<br>
• Consider wearing a mask around others and practicing physical distancing.<br>
• If you develop any symptoms, isolate immediately and arrange for testing."""
        else:
            advice = """• Your symptoms are mild and could be due to a common cold, allergies, or other respiratory infections.<br>
• Rest, stay hydrated, and take over-the-counter medications as needed for symptom relief.<br>
• Monitor your symptoms and be alert for any worsening, especially the development of fever or breathing difficulties.<br>
• Practice good hand hygiene and consider wearing a mask in public settings.<br>
• If new or worsening symptoms develop, consider COVID-19 testing and consult with a healthcare provider."""

    elif condition == "Asthma":
        severity = answers.get("asthma_severity", "")
        has_attacks = answers.get("asthma_attacks", "") == "Yes"
        uses_inhaler = answers.get("asthma_inhaler_use", "") == "Yes"

        if severity == "Severe" or has_attacks:
            if uses_inhaler:
                advice = """• Your asthma appears to be severe or not well controlled.<br>
• Continue using your inhaler as prescribed and monitor your symptoms closely.<br>
• Avoid known triggers such as smoke, dust, pets, or cold air.<br>
• Seek emergency care if you experience increased difficulty breathing or frequent attacks."""
            else:
                advice = """• Your asthma appears to be severe or not well controlled.<br>
• You should consult a healthcare provider immediately for proper medication and treatment.<br>
• An inhaler may be necessary — please don't delay medical evaluation.<br>
• Avoid known triggers such as smoke, dust, pets, or cold air, and monitor your breathing closely."""
        
        elif severity == "Moderate":
            if uses_inhaler:
                advice = """• Your asthma is moderate. Keep using your inhaler as needed and follow your treatment plan.<br>
• Avoid asthma triggers like allergens and cold air.<br>
• Track your symptoms regularly and report any changes to your doctor."""
            else:
                advice = """• Your asthma is moderate. Consider consulting a doctor about using an inhaler if not already prescribed.<br>
• Avoid triggers and stay alert for any worsening symptoms.<br>
• Schedule regular checkups to keep your condition under control."""
        
        else:  # Mild asthma
            if uses_inhaler:
                advice = """• Your asthma appears mild and well-managed.<br>
• Continue using your inhaler only when needed.<br>
• Maintain a healthy lifestyle, avoid triggers, and attend regular check-ups."""
            else:
                advice = """• Your asthma seems mild. That's great!<br>
• Even without an inhaler, be mindful of symptoms and avoid environmental triggers.<br>
• Maintain good air quality at home and monitor your condition over time."""

    elif condition == "Flu":
        fever = answers.get("flu_fever", "")
        body_aches = answers.get("flu_body_aches", "")
        cough = answers.get("flu_cough", "")
        fatigue = answers.get("flu_fatigue", "")
        sore_throat = answers.get("flu_sore_throat", "")
        nasal = answers.get("flu_nasal", "")

        strong_symptoms = 0
        if "High" in fever or "Moderate" in fever:
            strong_symptoms += 1
        if body_aches in ["Moderate", "Severe"]:
            strong_symptoms += 1
        if cough in ["Dry cough", "Wet cough"]:
            strong_symptoms += 1
        if fatigue in ["Moderate fatigue", "Severe fatigue"]:
            strong_symptoms += 1
        if sore_throat in ["Moderate sore throat", "Severe sore throat"]:
            strong_symptoms += 1
        if nasal in ["Moderate congestion", "Severe congestion"]:
            strong_symptoms += 1

        if strong_symptoms >= 3:
            advice = """• Your symptoms strongly suggest the flu.<br>
• Rest and stay well hydrated.<br>
• You can take over-the-counter medications like acetaminophen or ibuprofen to relieve fever and body aches.<br>
• If symptoms worsen or you have trouble breathing, consult a doctor immediately.<br>
• Avoid contact with others to prevent spreading the virus."""
        elif strong_symptoms == 1 or strong_symptoms == 2:
            advice = """• You have some flu-like symptoms.<br>
• Monitor how you're feeling over the next few days.<br>
• Rest and drink fluids.<br>
• If symptoms increase in intensity or new symptoms appear, consider seeking medical advice."""
        else:
            advice = """• Your symptoms are mild and may not be related to the flu.<br>
• Maintain good hygiene and take care of your immune system.<br>
• If symptoms worsen, don't hesitate to consult a healthcare provider."""

    # Format the advice template with symptoms and recommendations
    advice_message = advice_templates[condition].format(
        symptoms=symptoms_text, 
        advice=advice
    )

    # Add doctor suggestions if available for this condition
    if condition in doctor_suggestions:
        doctors = doctor_suggestions[condition]
        doctor_html = """
        <div class="doctor-suggestions-container">
            <h4>Suggested doctors:</h4>
            <ul class="doctor-list">
        """
        for doctor in doctors:
            doctor_html += f"""
            <li class="doctor-item">
                <strong>{doctor['name']}</strong> ({doctor['specialty']})<br>
                {doctor['location']}<br>
                Contact: {doctor['contact']}
            </li>
            """
        doctor_html += """
            </ul>
        </div>
        """
        advice_message += doctor_html
    
    return advice_message

def generate_question_controls(question):
    """Generate HTML controls based on question type"""
    q_type = question.get("type", "options")
    
    if q_type == "options":
        options = question.get("options", ["Yes", "No"])
        condition = question.get("condition", "")  # Check if we have condition info
        buttons = ""
        for option in options:
            # Determine the semantic class based on the option's meaning and context
            button_class = ""
            
            # Special case for "No" in diabetes questions - use info class (blue)
            if condition == "Diabetes" and option.lower() == "no":
                button_class = "info"
            # Standard positive responses
            elif option.lower() == "yes" or option.lower() == "good":
                button_class = "positive"
            # Standard negative responses (except for diabetes "No")
            elif option.lower() == "no" or option.lower() == "bad":
                button_class = "negative"
            # Neutral/informational responses
            elif option.lower() == "normal" or option.lower() == "severe":
                button_class = "info"  # Use info class for Normal and Severe
                
            # Escape apostrophes in the JavaScript string to prevent syntax errors
            option_escaped = option.replace("'", "\\'").replace('"', '\\"')
            buttons += f"<button class=\"{button_class}\" onclick=\"handleWelcomeButtonClick('{option_escaped}')\">{option}</button> "
        return buttons
        
    elif q_type == "checkboxes":
        options = question.get("options", [])
        checkboxes = "<div class='checkbox-container'>"
        
        for option in options:
            checkboxes += f"""
            <div class='checkbox-item'>
                <input type='checkbox' id='{option.replace(" ", "_")}' value='{option}'>
                <label for='{option.replace(" ", "_")}'>{option}</label>
            </div>
            """
        
        checkboxes += "</div><button onclick='handleCheckboxSubmission()'>Submit</button>"
        return checkboxes
        
    elif q_type == "text":
        return """
        <div class='text-input-container'>
            <input type='text' id='text-response' placeholder='Type your response here...'>
            <button onclick='handleTextSubmission()'>Submit</button>
        </div>
        """
    
    return ""
def get_response(msg, user_id, has_existing_messages=False):
    """
    Main function to generate responses based on user input and conversation state
    """
    # Initialize user state and message history
    if user_id not in user_states:
        user_states[user_id] = {"step": "welcome", "has_shown_welcome": False}
    if user_id not in message_history:
        message_history[user_id] = []

    state = user_states[user_id]
    
    # Welcome message
    if not state["has_shown_welcome"] and not has_existing_messages:
        state["has_shown_welcome"] = True
        welcome_message = """
        <h3>Welcome to MediBOT!</h3>
        <p>I'm here to help with your health concerns. You can:</p>
        <button onclick="handleWelcomeButtonClick('Take an appointment')">Take an appointment</button>
        <button onclick="handleWelcomeButtonClick('Medical check-up')">Medical check-up</button>
        <button onclick="handleWelcomeButtonClick('Health history')">Health History</button>
        """
        message_history[user_id].append({
            "user": "Hello", 
            "bot": welcome_message,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return welcome_message
    
    # Medical questionnaire flow
    if state["step"] == "medical_questions":
        condition = state.get("condition", "")
        question_index = state.get("question_index", 0)
        answers = state.get("answers", {})
        
        if question_index > 0:
            current_question = medical_checkup_flow[condition][question_index - 1]
            question_tag = current_question.get("tag", "")
            answers[question_tag] = msg
            state["answers"] = answers
        
        if question_index >= len(medical_checkup_flow[condition]):
            state["step"] = "completed"
            medical_advice = generate_medical_advice(condition, answers)
            message_history[user_id].append({
                "user": msg, 
                "bot": medical_advice,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            return medical_advice
        
        current_question = medical_checkup_flow[condition][question_index]
        state["question_index"] = question_index + 1
        response = f"{current_question['question']}<br><br>{generate_question_controls(current_question)}"
        message_history[user_id].append({
            "user": msg, 
            "bot": response,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return response
    
    # HEALTH HISTORY - FINAL FIXED VERSION
    elif msg.lower() == "health history":
        base_user_id = user_id.split("_")[0]
        consultations = []
        
        # Collect all consultations from message history
        for uid, history in message_history.items():
            if uid.startswith(base_user_id):
                for item in history:
                    if "bot" in item and "Based on your" in item["bot"]:
                        bot_msg = item["bot"]
                        clean_text = re.sub(r'<[^>]+>', '', bot_msg)
                        
                        # Extract condition name
                        condition_match = re.search(r"Based on your (?:answers about your |answers about |)(.+?)(?: symptoms|):", clean_text)
                        if not condition_match:
                            continue
                        condition = condition_match.group(1).strip().capitalize()
                        
                        # Extract the actual advice text (after the colon)
                        advice_start = clean_text.find("):") + 2
                        symptoms_text = clean_text[advice_start:].strip()
                        
                        # Clean and format the symptoms text
                        symptoms_text = re.sub(r'^\W+', '', symptoms_text)  # Remove leading punctuation
                        symptoms_text = symptoms_text.split('\n')[0]  # Take first line only
                        symptoms_text = symptoms_text[:200] + "..." if len(symptoms_text) > 200 else symptoms_text
                        
                        # Format timestamp
                        timestamp = item.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                        try:
                            date_str = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S").strftime("%B %d, %Y at %H:%M")
                        except:
                            date_str = "Recent consultation"
                        
                        consultations.append({
                            "condition": condition,
                            "date": date_str,
                            "symptoms": symptoms_text
                        })

        # Generate the health history report
        if consultations:
            # Group by condition
            grouped = {}
            for consult in consultations:
                if consult["condition"] not in grouped:
                    grouped[consult["condition"]] = []
                grouped[consult["condition"]].append(consult)
            
            report = """
            <div class="health-history-report">
                <h3>🩺 Your Complete Health History</h3>
                <p>Here are all your previous medical checkups:</p>
            """
            
            for condition, entries in grouped.items():
                report += f"""
                <div class="condition-section">
                    <h4>{condition}</h4>
                    <ul class="condition-entries">
                """
                
                for entry in sorted(entries, key=lambda x: x["date"], reverse=True):
                    report += f"""
                    <li>{entry['date']}: {entry['symptoms']}</li>
                    """
                
                report += """
                    </ul>
                </div>
                """
            
            report += "</div>"
        else:
            report = "<p>No previous medical checkups found in your history.</p>"

        message_history[user_id].append({
            "user": msg, 
            "bot": report,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return report

    # Other conversation flows (appointments, greetings, etc.)
    elif msg == "New medical check-up" or (msg == "Medical check-up" and state["step"] != "medical_questions"):
        conditions = list(medical_checkup_flow.keys())
        condition_buttons = "".join(
            f"<button onclick=\"handleWelcomeButtonClick('Check {condition}')\">{condition}</button> "
            for condition in conditions
        )
        response = f"What would you like to check?<br><br>{condition_buttons}"
        message_history[user_id].append({
            "user": msg, 
            "bot": response,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return response
    
    elif msg.startswith("Check ") and msg[6:] in medical_checkup_flow:
        condition = msg[6:]
        state.update({
            "step": "medical_questions",
            "condition": condition,
            "question_index": 0,
            "answers": {}
        })
        first_question = medical_checkup_flow[condition][0]
        response = f"I'll help you evaluate your {condition.lower()} symptoms with a few questions.<br><br>" \
                   f"{first_question['question']}<br><br>" \
                   f"{generate_question_controls(first_question)}"
        state["question_index"] = 1
        message_history[user_id].append({
            "user": msg, 
            "bot": response,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return response
    
    elif (any(keyword in msg for keyword in ["appointment", "book", "schedule", "doctor"]) or 
          msg.lower() == "take an appointment") and state["step"] not in ["medical_questions"]:
        state["step"] = "appointment_form"
        appointment_form = """
        <div id="appointment-form-container">
            <h3>Book an Appointment</h3>
            <form onsubmit="submitAppointmentForm(event)">
                <input type="text" id="appointment-name" placeholder="Your Name" required>
                <input type="tel" id="appointment-phone" placeholder="Phone Number" required>
                <input type="date" id="appointment-date" required min="">
                <input type="time" id="appointment-time" required min="09:00" max="17:00">
                <input type="text" id="appointment-reason" placeholder="Reason for Visit" required>
                <button type="submit">Book Appointment</button>
            </form>
        </div>
        <script>
            document.getElementById('appointment-date').min = new Date().toISOString().split('T')[0];
        </script>
        """
        message_history[user_id].append({
            "user": msg, 
            "bot": appointment_form,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return appointment_form
    
    elif any(greeting in msg for greeting in ["hi", "hello", "hey", "greetings"]):
        response = "Hello! How can I assist you with your health concerns today?<br><br>" + \
                   "<button onclick=\"handleWelcomeButtonClick('Take an appointment')\">Take an appointment</button> " + \
                   "<button onclick=\"handleWelcomeButtonClick('Medical check-up')\">Medical check-up</button>"
        message_history[user_id].append({
            "user": msg, 
            "bot": response,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return response
    
    elif any(thanks in msg for thanks in ["thank", "thanks"]):
        response = random.choice([
            "You're welcome! Don't hesitate to reach out if you have any other questions.",
            "Happy to help! Is there anything else you'd like to know?",
            "Glad I could assist. Take care and stay healthy!"
        ]) + "<br><br>" + \
        "<button onclick=\"handleWelcomeButtonClick('Take an appointment')\">Take an appointment</button> " + \
        "<button onclick=\"handleWelcomeButtonClick('Medical check-up')\">Medical check-up</button>"
        message_history[user_id].append({
            "user": msg, 
            "bot": response,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return response
    
    else:
        response = "I'm not sure I understand. Would you like to:<br><br>" + \
                   "<button onclick=\"handleWelcomeButtonClick('Take an appointment')\">Take an appointment</button> " + \
                   "<button onclick=\"handleWelcomeButtonClick('Medical check-up')\">Medical check-up</button>"
        message_history[user_id].append({
            "user": msg, 
            "bot": response,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return response





def reset_chat(user_id):
    """Reset the chat state for a user"""
    # Clear the user state
    if user_id in user_states:
        user_states[user_id] = {"step": "welcome", "has_shown_welcome": False}
    
    # Clear the message history for this user
    if user_id in message_history:
        message_history[user_id] = []
    
    return "Chat has been reset. How can I help you today?"