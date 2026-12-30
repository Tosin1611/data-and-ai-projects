import re

from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

mongo_client = None
records_collection = None


def init_mongo_records(uri, db_name, collection_name, client=None, seed_demo=False):
    global mongo_client, records_collection

    # Give up after 5 seconds if MongoDB is not running, not the default 30
    mongo_client = client or MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = mongo_client[db_name]
    records_collection = db[collection_name]

    # The database itself refuses two records with the same patient ID
    records_collection.create_index("patient_id", unique=True)

    if seed_demo and records_collection.count_documents({}) == 0:
        seed_default_patient_records()


def seed_default_patient_records():
    records_collection.insert_many([
        {
            "patient_id": "P001",
            "full_name": "Alice Johnson",
            "age": 42,
            "sex": "Female",
            "blood_pressure": "130/85",
            "cholesterol": "205",
            "fasting_blood_sugar": "No",
            "exercise_angina": "No",
            "resting_ecg": "Normal",
            "medical_history": "Hypertension",
            "appointments": [
                {"date": "2026-03-20", "details": "Routine cardiac review"}
            ],
            "prescriptions": [
                {"date": "2026-03-10", "drug": "Lisinopril", "dosage": "10mg daily"}
            ],
            "consultation_notes": [
                {"date": "2026-03-10", "clinician": "clinician1", "note": "Stable blood pressure."}
            ]
        }
    ])


def create_patient_record(record):
    """Add a new patient. Returns False if the patient ID is already used."""
    try:
        records_collection.insert_one({
            **record, "appointments": [], "prescriptions": [], "consultation_notes": []
        })
        return True
    except DuplicateKeyError:
        return False


def get_patient_record(patient_id):
    return records_collection.find_one({"patient_id": patient_id}, {"_id": 0})


def search_patient_records(patient_id=None, full_name=None):
    query = {}
    if patient_id:
        query["patient_id"] = patient_id
    if full_name:
        query["full_name"] = {"$regex": re.escape(full_name), "$options": "i"}
    if not query:
        return []          # an empty search must not return every patient

    return list(records_collection.find(query, {"_id": 0}).limit(50))


def update_patient_basic_details(patient_id, updates):
    return records_collection.update_one(
        {"patient_id": patient_id},
        {"$set": updates}
    )


def add_consultation_note(patient_id, clinician, note, date):
    return records_collection.update_one(
        {"patient_id": patient_id},
        {"$push": {
            "consultation_notes": {
                "date": date,
                "clinician": clinician,
                "note": note
            }
        }}
    )


def edit_consultation_note(patient_id, index, clinician, new_note):
    """Change one note. The old wording is kept, because medical records must not lose history."""
    record = get_patient_record(patient_id)
    if record is None or index >= len(record["consultation_notes"]):
        return False
    old_note = record["consultation_notes"][index]["note"]
    path = f"consultation_notes.{index}"
    records_collection.update_one(
        {"patient_id": patient_id},
        {"$set": {f"{path}.note": new_note, f"{path}.edited_by": clinician},
         "$push": {f"{path}.previous_versions": old_note}}
    )
    return True


def add_prescription(patient_id, drug, dosage, date):
    return records_collection.update_one(
        {"patient_id": patient_id},
        {"$push": {
            "prescriptions": {
                "date": date,
                "drug": drug,
                "dosage": dosage
            }
        }}
    )


def add_appointment(patient_id, date, details):
    return records_collection.update_one(
        {"patient_id": patient_id},
        {"$push": {
            "appointments": {
                "date": date,
                "details": details
            }
        }}
    )
