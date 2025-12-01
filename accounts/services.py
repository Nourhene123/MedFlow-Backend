from typing import Dict, Type

from django.db import transaction

from .models import (
    User,
    Admin,
    Manager,
    Medecin,
    Receptionniste,
    Patient,
)

USER_TYPE_MODEL_MAP: Dict[str, Type[User]] = {
    'ADMIN': Admin,
    'MANAGER': Manager,
    'DOCTOR': Medecin,
    'RECEPTIONIST': Receptionniste,
    'PATIENT': Patient,
}


def create_typed_user(*, password: str | None = None, **validated_data) -> User:
    """Create the correct inherited model instance based on user_type."""
    user_type = validated_data.get('user_type')
    model = USER_TYPE_MODEL_MAP.get(user_type, User)

    with transaction.atomic():
        user = model.objects.create(**validated_data)
        if password:
            user.set_password(password)
            user.save(update_fields=['password'])
    return user
