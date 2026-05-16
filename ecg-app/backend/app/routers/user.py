from fastapi import APIRouter, HTTPException
from pydantic import BaseModel as PydanticBase     # for request body validation

router = APIRouter(prefix="/ecg", tags=["ECG Processing"])