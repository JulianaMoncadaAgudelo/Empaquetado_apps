"""
Pruebas de validación de los schemas Pydantic (UserStorySchema, TaskSchema).
"""
import pytest
from datetime import datetime
from pydantic import ValidationError

from schemas import UserStorySchema, UserStorySchemas, TaskSchema, TaskSchemas


class TestUserStorySchema:
    """Validación de UserStorySchema."""

    def test_valid_user_story(self):
        """Acepta datos válidos con campos obligatorios."""
        data = {
            "project": "Proyecto Test",
            "role": "Usuario",
            "goal": "quiero hacer login",
            "reason": "para acceder a mi cuenta",
            "description": "Descripción larga de la historia de usuario."
        }
        schema = UserStorySchema(**data)
        assert schema.project == data["project"]
        assert schema.role == data["role"]
        assert schema.priority == "media"

    def test_user_story_with_all_fields(self):
        """Acepta todos los campos opcionales válidos."""
        data = {
            "project": "P",
            "role": "R",
            "goal": "G",
            "reason": "R",
            "description": "D",
            "priority": "alta",
            "story_points": 5,
            "effort_hours": 8.5
        }
        schema = UserStorySchema(**data)
        assert schema.story_points == 5
        assert schema.effort_hours == 8.5
        assert schema.priority == "alta"

    def test_story_points_must_be_1_to_8(self):
        """story_points debe estar entre 1 y 8."""
        data = {
            "project": "P", "role": "R", "goal": "G", "reason": "R", "description": "D",
            "story_points": 0
        }
        with pytest.raises(ValidationError):
            UserStorySchema(**data)
        data["story_points"] = 9
        with pytest.raises(ValidationError):
            UserStorySchema(**data)
        data["story_points"] = 1
        schema = UserStorySchema(**data)
        assert schema.story_points == 1
        schema = UserStorySchema(**{**data, "story_points": 8})
        assert schema.story_points == 8

    def test_missing_required_fields(self):
        """Falla si falta algún campo obligatorio."""
        with pytest.raises(ValidationError):
            UserStorySchema(project="P", role="R")  # faltan goal, reason, description


class TestTaskSchema:
    """Validación de TaskSchema."""

    def test_valid_task(self):
        """Acepta título y opcionales por defecto."""
        schema = TaskSchema(title="Tarea de prueba")
        assert schema.title == "Tarea de prueba"
        assert schema.priority == "media"
        assert schema.status == "pendiente"

    def test_task_with_all_fields(self):
        """Acepta todos los campos opcionales."""
        data = {
            "title": "Tarea",
            "description": "Desc",
            "priority": "alta",
            "effort_hours": 4.0,
            "status": "en_progreso",
            "assigned_to": "Juan",
            "user_story_id": 1
        }
        schema = TaskSchema(**data)
        assert schema.status == "en_progreso"
        assert schema.user_story_id == 1

    def test_task_title_required(self):
        """title es obligatorio."""
        with pytest.raises(ValidationError):
            TaskSchema()


class TestUserStorySchemas:
    """Validación de UserStorySchemas (lista)."""

    def test_valid_list(self):
        """Acepta total y lista de UserStorySchema."""
        schemas = UserStorySchemas(
            total=1,
            user_stories=[UserStorySchema(
                project="P", role="R", goal="G", reason="R", description="D"
            )]
        )
        assert schemas.total == 1
        assert len(schemas.user_stories) == 1


class TestTaskSchemas:
    """Validación de TaskSchemas (lista)."""

    def test_valid_list(self):
        """Acepta total y lista de TaskSchema."""
        schemas = TaskSchemas(
            total=1,
            tasks=[TaskSchema(title="T1")]
        )
        assert schemas.total == 1
        assert len(schemas.tasks) == 1

