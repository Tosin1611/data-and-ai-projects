import unittest

from db.mongo_records import get_patient_record
from tests.helpers import AppTestCase

NEW_PATIENT = {
    "patient_id": "P002", "full_name": "Ben Okoro", "age": "51", "sex": "Male",
    "blood_pressure": "120/80", "cholesterol": "190", "fasting_blood_sugar": "No",
    "exercise_angina": "Yes", "resting_ecg": "Normal",
    "medical_history": "None"
}


class TestClinicianRoutes(AppTestCase):
    def setUp(self):
        super().setUp()
        self.login("clinicianuser")

    def search(self, **fields):
        return self.client.post("/clinician/dashboard", data=fields)

    def test_search_finds_patient_by_part_of_name(self):
        self.assertIn(b"Alice Johnson", self.search(full_name="alice").data)

    def test_empty_search_returns_nobody(self):
        self.assertNotIn(b"Alice Johnson", self.search().data)

    def test_search_symbols_are_not_treated_as_a_pattern(self):
        self.assertNotIn(b"Alice Johnson", self.search(full_name=".*").data)
        self.assertNotIn(b"Alice Johnson", self.search(full_name="A....").data)

    def test_patient_names_stay_out_of_the_log(self):
        with self.assertLogs(level="INFO") as logs:
            self.search(full_name="alice")
        self.assertNotIn("alice", " ".join(logs.output).lower())

    def test_create_patient(self):
        response = self.client.post("/clinician/patient/new", data=NEW_PATIENT, follow_redirects=True)
        self.assertIn(b"Patient record created successfully.", response.data)
        self.assertEqual(get_patient_record("P002")["age"], 51)

    def test_duplicate_patient_id_is_refused(self):
        response = self.client.post("/clinician/patient/new", data={**NEW_PATIENT, "patient_id": "P001"},
                                    follow_redirects=True)
        self.assertIn(b"already in use", response.data)
        self.assertEqual(get_patient_record("P001")["full_name"], "Alice Johnson")

    def test_update_patient(self):
        self.client.post("/clinician/patient/P001/update", data={**NEW_PATIENT, "full_name": "Alice Johnson"})
        record = get_patient_record("P001")
        self.assertEqual((record["age"], record["blood_pressure"]), (51, "120/80"))
        self.assertEqual(record["sex"], "Female")

    def test_add_note_prescription_and_appointment(self):
        for path, fields, name in [
            ("add_note", {"note": "Feeling well"}, "consultation_notes"),
            ("add_prescription", {"drug": "Aspirin", "dosage": "75mg daily"}, "prescriptions"),
            ("add_appointment", {"details": "Follow up"}, "appointments"),
        ]:
            with self.subTest(path=path):
                self.client.post(f"/clinician/patient/P001/{path}", data={"date": "2026-04-01", **fields})
                self.assertEqual(len(get_patient_record("P001")[name]), 2)

    def test_edit_note_keeps_the_old_wording(self):
        self.client.post("/clinician/patient/P001/edit_note/0", data={"note": "Pressure slightly raised."})
        note = get_patient_record("P001")["consultation_notes"][0]
        self.assertEqual(note["note"], "Pressure slightly raised.")
        self.assertEqual(note["previous_versions"], ["Stable blood pressure."])
        self.assertEqual(note["edited_by"], "clinicianuser")

    def test_edit_missing_note_is_refused(self):
        response = self.client.post("/clinician/patient/P001/edit_note/7", data={"note": "Hello there"},
                                    follow_redirects=True)
        self.assertIn(b"Consultation note not found.", response.data)

    def test_missing_patient_is_not_reported_as_saved(self):
        response = self.client.post("/clinician/patient/P999/add_note",
                                    data={"note": "Feeling well", "date": "2026-04-01"}, follow_redirects=True)
        self.assertIn(b"Patient record not found.", response.data)
        self.assertNotIn(b"successfully", response.data)


if __name__ == "__main__":
    unittest.main()
