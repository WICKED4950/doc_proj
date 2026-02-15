from db import PatientsDB

db = PatientsDB()
db.connect()

reg = db.add_patient("Boring", 18, "Male", "1234567890")
print("New patient reg_no:", reg)

print("Patient:", db.get_patient(reg))
print("Search:", db.search_patients("Bor"))

db.close()

from db import InteractionsDB

db = InteractionsDB("patients.db")
db.connect()

iid = db.add_interaction(
    patient_id=1,
    causes=["Mosquito bite", "Travel history"],
    clinical_examination=["Petechiae"],
    clinical_presentation=["High fever", "Body pain", "Rash"],
    lab_investigation=["Low platelets", "High hematocrit"],
    diseases=["Dengue", "Viral fever"]
)

print("Saved interaction:", iid)
print(db.get_interactions(1))

db.close()
