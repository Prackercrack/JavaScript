from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
from enum import Enum

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Sistema Primera Intervención Médica", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Enums for medical data
class Sexo(str, Enum):
    MASCULINO = "masculino"
    FEMENINO = "femenino"
    
class EstadoConsciencia(str, Enum):
    CONSCIENTE = "consciente"
    SOMNOLIENTO = "somnoliento"
    INCONSCIENTE = "inconsciente"
    CONFUSO = "confuso"

class TipoLesion(str, Enum):
    FRACTURA = "fractura"
    HERIDA = "herida"
    QUEMADURA = "quemadura"
    CONTUSION = "contusion"
    DOLOR = "dolor"
    INFLAMACION = "inflamacion"

# Medical Models
class DatosPaciente(BaseModel):
    nombre: str
    sexo: Sexo
    edad: int

class SignosVitales(BaseModel):
    presion_sistolica: Optional[int] = None
    presion_diastolica: Optional[int] = None
    saturacion_oxigeno: Optional[int] = None
    glucosa: Optional[int] = None
    fecha_medicion: datetime = Field(default_factory=datetime.utcnow)

class Lesion(BaseModel):
    tipo: TipoLesion
    zona_corporal: str  # ej: "brazo_izquierdo", "cabeza", "torax"
    descripcion: Optional[str] = None
    coordenadas: Optional[Dict[str, float]] = None  # para mapa corporal x,y

class HistorialMedico(BaseModel):
    es_diabetico: Optional[bool] = None
    es_hipertenso: Optional[bool] = None
    medicamentos: List[str] = []
    alergias: List[str] = []

class EstadoClinico(BaseModel):
    estado_consciencia: EstadoConsciencia
    dolencias_principales: List[str] = []
    observaciones: Optional[str] = None

class EvaluacionMedica(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    datos_paciente: Optional[DatosPaciente] = None
    signos_vitales: List[SignosVitales] = []
    lesiones: List[Lesion] = []
    historial_medico: Optional[HistorialMedico] = None
    estado_clinico: Optional[EstadoClinico] = None
    fecha_creacion: datetime = Field(default_factory=datetime.utcnow)
    fecha_actualizacion: datetime = Field(default_factory=datetime.utcnow)
    bombero_responsable: Optional[str] = None
    ubicacion_incidente: Optional[str] = None

# DTOs for API
class EvaluacionCreate(BaseModel):
    bombero_responsable: Optional[str] = None
    ubicacion_incidente: Optional[str] = None

class DatosPacienteUpdate(BaseModel):
    nombre: str
    sexo: Sexo
    edad: int

class SignosVitalesUpdate(BaseModel):
    presion_sistolica: Optional[int] = None
    presion_diastolica: Optional[int] = None
    saturacion_oxigeno: Optional[int] = None
    glucosa: Optional[int] = None

class LesionUpdate(BaseModel):
    tipo: TipoLesion
    zona_corporal: str
    descripcion: Optional[str] = None
    coordenadas: Optional[Dict[str, float]] = None

class HistorialMedicoUpdate(BaseModel):
    es_diabetico: Optional[bool] = None
    es_hipertenso: Optional[bool] = None
    medicamentos: List[str] = []
    alergias: List[str] = []

class EstadoClinicoUpdate(BaseModel):
    estado_consciencia: EstadoConsciencia
    dolencias_principales: List[str] = []
    observaciones: Optional[str] = None

# Utility functions
def evaluar_presion_arterial(sistolica: int, diastolica: int, edad: int, sexo: Sexo, es_hipertenso: bool = False, medicamentos: List[str] = []):
    """Evalúa si los valores de presión arterial están dentro de rangos normales considerando contexto"""
    alertas = []
    
    # Rangos base por edad
    if edad < 18:
        sistolica_normal = (90, 120)
        diastolica_normal = (60, 80)
    elif edad < 60:
        sistolica_normal = (90, 140)
        diastolica_normal = (60, 90)
    else:
        sistolica_normal = (90, 150)
        diastolica_normal = (60, 90)
    
    # Evaluar sistólica
    if sistolica < sistolica_normal[0]:
        alertas.append(f"Presión sistólica baja ({sistolica})")
    elif sistolica > sistolica_normal[1]:
        alertas.append(f"Presión sistólica alta ({sistolica})")
    
    # Evaluar diastólica
    if diastolica < diastolica_normal[0]:
        alertas.append(f"Presión diastólica baja ({diastolica})")
    elif diastolica > diastolica_normal[1]:
        alertas.append(f"Presión diastólica alta ({diastolica})")
    
    # Consideraciones especiales
    if es_hipertenso and any("antihipertensivo" in med.lower() for med in medicamentos):
        alertas.append("Paciente hipertenso en tratamiento - verificar adherencia")
    
    return {
        "valores": f"{sistolica}/{diastolica}",
        "estado": "normal" if not alertas else "alerta",
        "alertas": alertas
    }

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Sistema Primera Intervención Médica - API v1.0"}

@api_router.post("/evaluaciones", response_model=EvaluacionMedica)
async def crear_evaluacion(evaluacion: EvaluacionCreate):
    """Crear nueva evaluación médica"""
    nueva_evaluacion = EvaluacionMedica(
        bombero_responsable=evaluacion.bombero_responsable,
        ubicacion_incidente=evaluacion.ubicacion_incidente
    )
    
    await db.evaluaciones_medicas.insert_one(nueva_evaluacion.dict())
    return nueva_evaluacion

@api_router.get("/evaluaciones", response_model=List[EvaluacionMedica])
async def obtener_evaluaciones():
    """Obtener todas las evaluaciones médicas"""
    evaluaciones = await db.evaluaciones_medicas.find().sort("fecha_creacion", -1).to_list(100)
    return [EvaluacionMedica(**evaluacion) for evaluacion in evaluaciones]

@api_router.get("/evaluaciones/{evaluacion_id}", response_model=EvaluacionMedica)
async def obtener_evaluacion(evaluacion_id: str):
    """Obtener evaluación específica"""
    evaluacion = await db.evaluaciones_medicas.find_one({"id": evaluacion_id})
    if not evaluacion:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    return EvaluacionMedica(**evaluacion)

@api_router.put("/evaluaciones/{evaluacion_id}/datos-paciente")
async def actualizar_datos_paciente(evaluacion_id: str, datos: DatosPacienteUpdate):
    """Actualizar datos del paciente"""
    resultado = await db.evaluaciones_medicas.update_one(
        {"id": evaluacion_id},
        {
            "$set": {
                "datos_paciente": datos.dict(),
                "fecha_actualizacion": datetime.utcnow()
            }
        }
    )
    
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    
    evaluacion = await db.evaluaciones_medicas.find_one({"id": evaluacion_id})
    return EvaluacionMedica(**evaluacion)

@api_router.post("/evaluaciones/{evaluacion_id}/signos-vitales")
async def agregar_signos_vitales(evaluacion_id: str, signos: SignosVitalesUpdate):
    """Agregar nueva medición de signos vitales"""
    nuevos_signos = SignosVitales(**signos.dict())
    
    resultado = await db.evaluaciones_medicas.update_one(
        {"id": evaluacion_id},
        {
            "$push": {"signos_vitales": nuevos_signos.dict()},
            "$set": {"fecha_actualizacion": datetime.utcnow()}
        }
    )
    
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    
    evaluacion = await db.evaluaciones_medicas.find_one({"id": evaluacion_id})
    return EvaluacionMedica(**evaluacion)

@api_router.post("/evaluaciones/{evaluacion_id}/lesiones")
async def agregar_lesion(evaluacion_id: str, lesion: LesionUpdate):
    """Agregar nueva lesión"""
    nueva_lesion = Lesion(**lesion.dict())
    
    resultado = await db.evaluaciones_medicas.update_one(
        {"id": evaluacion_id},
        {
            "$push": {"lesiones": nueva_lesion.dict()},
            "$set": {"fecha_actualizacion": datetime.utcnow()}
        }
    )
    
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    
    evaluacion = await db.evaluaciones_medicas.find_one({"id": evaluacion_id})
    return EvaluacionMedica(**evaluacion)

@api_router.put("/evaluaciones/{evaluacion_id}/historial-medico")
async def actualizar_historial_medico(evaluacion_id: str, historial: HistorialMedicoUpdate):
    """Actualizar historial médico"""
    resultado = await db.evaluaciones_medicas.update_one(
        {"id": evaluacion_id},
        {
            "$set": {
                "historial_medico": historial.dict(),
                "fecha_actualizacion": datetime.utcnow()
            }
        }
    )
    
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    
    evaluacion = await db.evaluaciones_medicas.find_one({"id": evaluacion_id})
    return EvaluacionMedica(**evaluacion)

@api_router.put("/evaluaciones/{evaluacion_id}/estado-clinico")
async def actualizar_estado_clinico(evaluacion_id: str, estado: EstadoClinicoUpdate):
    """Actualizar estado clínico"""
    resultado = await db.evaluaciones_medicas.update_one(
        {"id": evaluacion_id},
        {
            "$set": {
                "estado_clinico": estado.dict(),
                "fecha_actualizacion": datetime.utcnow()
            }
        }
    )
    
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    
    evaluacion = await db.evaluaciones_medicas.find_one({"id": evaluacion_id})
    return EvaluacionMedica(**evaluacion)

@api_router.post("/evaluaciones/{evaluacion_id}/evaluar-presion")
async def evaluar_presion(evaluacion_id: str, sistolica: int, diastolica: int):
    """Evaluar presión arterial en contexto del paciente"""
    evaluacion = await db.evaluaciones_medicas.find_one({"id": evaluacion_id})
    if not evaluacion:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    
    evaluacion_obj = EvaluacionMedica(**evaluacion)
    
    # Obtener datos del paciente para contexto
    edad = evaluacion_obj.datos_paciente.edad if evaluacion_obj.datos_paciente else 30
    sexo = evaluacion_obj.datos_paciente.sexo if evaluacion_obj.datos_paciente else Sexo.MASCULINO
    es_hipertenso = evaluacion_obj.historial_medico.es_hipertenso if evaluacion_obj.historial_medico else False
    medicamentos = evaluacion_obj.historial_medico.medicamentos if evaluacion_obj.historial_medico else []
    
    evaluacion_presion = evaluar_presion_arterial(sistolica, diastolica, edad, sexo, es_hipertenso, medicamentos)
    return evaluacion_presion

@api_router.delete("/evaluaciones/{evaluacion_id}")
async def eliminar_evaluacion(evaluacion_id: str):
    """Eliminar evaluación"""
    resultado = await db.evaluaciones_medicas.delete_one({"id": evaluacion_id})
    if resultado.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    return {"message": "Evaluación eliminada correctamente"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()