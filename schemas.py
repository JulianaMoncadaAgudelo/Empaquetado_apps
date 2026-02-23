"""
Schemas Pydantic para validación de datos de UserStory y Task
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal


class UserStorySchema(BaseModel):
    """Schema para una historia de usuario"""
    id: Optional[int] = None
    project: str = Field(..., description="Nombre del proyecto")
    role: str = Field(..., description="Rol de usuario en la historia")
    goal: str = Field(..., description="Objetivo de la historia de usuario")
    reason: str = Field(..., description="Razón de la historia de usuario")
    description: str = Field(..., description="Descripción completa de la historia")
    priority: Optional[str] = Field(default="media", description="Prioridad: baja, media, alta, bloqueante")
    story_points: Optional[int] = Field(None, ge=1, le=8, description="Puntos de historia estimados (1-8)")
    effort_hours: Optional[float] = Field(None, description="Horas estimadas para completar la historia")
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserStorySchemas(BaseModel):
    """Schema para múltiples historias de usuario"""
    total: int
    user_stories: list[UserStorySchema]


class TaskSchema(BaseModel):
    """Schema para una tarea"""
    id: Optional[int] = None
    title: str = Field(..., description="Título de la tarea")
    description: Optional[str] = Field(None, description="Descripción completa de la tarea")
    priority: Optional[str] = Field(default="media", description="Prioridad: baja, media, alta, bloqueante")
    effort_hours: Optional[float] = Field(None, description="Horas estimadas para completar la tarea")
    status: Optional[str] = Field(default="pendiente", description="Estado: pendiente, en_progreso, en_revision, completada")
    assigned_to: Optional[str] = Field(None, description="Persona del equipo asignada")
    category: Optional[str] = Field(None, description="Categoría de la tarea")
    risk_analysis: Optional[str] = Field(None, description="Análisis de riesgos")
    risk_mitigation: Optional[str] = Field(None, description="Plan de mitigación de riesgos")
    user_story_id: Optional[int] = Field(None, description="ID de la historia de usuario asociada")
    created_at: Optional[datetime] = Field(None, description="Fecha de creación (automática en BD)")

    class Config:
        from_attributes = True


class TaskSchemas(BaseModel):
    """Schema para múltiples tareas"""
    total: int
    tasks: list[TaskSchema]


