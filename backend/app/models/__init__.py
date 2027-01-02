"""ORM model registry imported by Alembic and application startup."""

from app.models.audit import AuditEvent
from app.models.consent import ConsentRecord
from app.models.data_export import DataExport
from app.models.document import MedicalDocument
from app.models.preference import UserPreference
from app.models.profile import UserProfile
from app.models.session import UserSession
from app.models.user import User
from app.models.verification_token import VerificationToken

__all__ = [
    "AuditEvent",
    "ConsentRecord",
    "DataExport",
    "MedicalDocument",
    "User",
    "UserPreference",
    "UserProfile",
    "UserSession",
    "VerificationToken",
]
