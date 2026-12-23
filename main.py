from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal, Optional
import json
app = FastAPI()




class Patient(BaseModel):

    id: Annotated[str, Field(..., description='ID of the patient', examples=['P001'])]
    name: Annotated[str, Field(..., description='Name of the patient')]
    city: Annotated[str, Field(..., description='City where the patient is living')]
    age: Annotated[int, Field(..., gt=0, lt=120, description='Age of the patient')]
    gender: Annotated[Literal['male', 'female', 'others'], Field(..., description='Gender of the patient')]
    height: Annotated[float, Field(..., gt=0, description='Height of the patient in mtrs')]
    weight: Annotated[float, Field(..., gt=0, description='Weight of the patient in kgs')]


# In Pydantic (v2), a computed field (@computed_field) is a read-only field whose value is dynamically calculated from other fields in the model, rather than provided directly by the user
    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight/(self.height**2),2)
        return bmi
    
    @computed_field
    @property
    def verdict(self) -> str:

        if self.bmi < 18.5:
            return 'Underweight'
        elif self.bmi < 25:
            return 'Normal'
        elif self.bmi < 30:
            return 'Normal'
        else:
            return 'Obese'




class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[int], Field(default=None, gt=0)]
    gender: Annotated[Optional[Literal['male', 'female']], Field(default=None)]
    height: Annotated[Optional[float], Field(default=None, gt=0)]
    weight: Annotated[Optional[float], Field(default=None, gt=0)]



@app.get("/")
def hello():
    return "hello"


def load_data():
    with open('patients.json','r') as f:
        data= json.load(f)
    return data    
    
@app.get("/view")
def view():
    data = load_data()
    return data


@app.get('/patient/{patient_id}')
def view_patient(patient_id: str = Path(..., description='ID of the patient in the DB', example='P001')):# three dots ka mtlb h ki required h
    # load all the patients
    data = load_data()

    if patient_id in data:
        return data[patient_id]
    raise HTTPException(status_code=404, detail='Patient not found')


@app.get('/sort')
def sort_patients(sort_by: str = Query(..., description='Sort on the basis of height, weight or bmi'), order: str = Query('asc', description='sort in asc or desc order')):

    valid_fields = ['height', 'weight', 'bmi']

    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f'Invalid field select from {valid_fields}')
    
    if order not in ['asc', 'desc']:
        raise HTTPException(status_code=400, detail='Invalid order select between asc and desc')
    
    data = load_data()

    sort_order = True if order=='desc' else False

    sorted_data = sorted(data.values(), key=lambda x: x.get(sort_by, 0), reverse=sort_order)

    return sorted_data    


def save_data(data):
    with open('patients.json', 'w') as f:
        json.dump(data, f)


@app.post('/create')
def create_patient(patient: Patient):

    # load existing data
    data = load_data()

    # check if the patient already exists
    if patient.id in data:
        raise HTTPException(status_code=400, detail='Patient already exists')

    # new patient add to the database
    data[patient.id] = patient.model_dump(exclude=['id'])

    # save into the json file
    save_data(data)

    return JSONResponse(status_code=201, content={'message':'patient created successfully'})

# • patient.model_dump(): Yeh Pydantic (v2) ka method hai jo patient object ko ek standard Python dictionary (dict) mein convert karta hai.
# • exclude=['id']: Yeh batata hai ki dictionary banate waqt id field ko chhod (exclude kar) diya jaye, taaki data duplicate na ho.
# • data[patient.id] = ...: Yeh data naam ki main dictionary mein ek naya entry add (ya update) karta hai, jiska key patient.id hoga aur value us patient ki baaki details hongi.
# {
#     "P101": {
#         "name": "Rahul",
#         "age": 30
#     }
# }    




@app.put('/edit/{patient_id}')
def update_patient(patient_id: str, patient_update: PatientUpdate):

    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')
    
    existing_patient_info = data[patient_id]

    updated_patient_info = patient_update.model_dump(exclude_unset=True)
# patient_update ek Pydantic object hai. model_dump() usko Python dictionary mein convert karta hai.

#### Without exclude_unset
# {  "name": None,  "age": None,  "height": None,  "weight": 75}
# Assuming optional fields default to None.

#### With exclude_unset
# {  "weight": 75}
# Only explicitly provided fields.



    for key, value in updated_patient_info.items():##updates the values
        existing_patient_info[key] = value

    #existing_patient_info -> pydantic object -> updated bmi + verdict


    #### Convert dictionary into Pydantic object
#     ID dobara add kyun ki?
# Kyunki JSON mein patient ID outer dictionary ki key hai, lekin Patient Pydantic model mein ID ek required field ho sakti hai.
# **existing_patient_info ka kya matlab hai?
# ** dictionary unpacking karta hai.
    existing_patient_info['id'] = patient_id
    patient_pydandic_obj = Patient(**existing_patient_info)
# Ab Pydantic model complete updated data ko validate karega. Agar BMI aur verdict @computed_field se defined hain, toh unki values updated weight aur height ke basis par calculate hongi.


    #####-> pydantic object -> dict
    # Convert Pydantic object back to dictionary
    existing_patient_info = patient_pydandic_obj.model_dump(exclude='id')

    # add this dict to data
    data[patient_id] = existing_patient_info

    # save data
    save_data(data)

    return JSONResponse(status_code=200, content={'message':'patient updated'})

@app.delete('/delete/{patient_id}')
def delete_patient(patient_id: str):

    # load data
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')
    
    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code=200, content={'message':'patient deleted'})    