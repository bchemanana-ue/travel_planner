from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from ..database import get_db
from .. import models
from ..max_auth import validate_max_init_data
from ..telegram_auth import validate_telegram_init_data


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# Имя пользователя для отображения
def build_display_name(init_data_user: dict) -> str | None:
    parts = [
        part.strip()
        for part in (
            init_data_user.get("first_name"),
            init_data_user.get("last_name")
        )
        if isinstance(part, str) and part.strip()
    ]

    if parts:
        return " ".join(parts)

    username = init_data_user.get("username")

    if isinstance(username, str) and username.strip():
        return username.strip()

    return None


# Поиск пользователя по идентификатору мессенджера
def find_user(
    db: Session,
    max_user_id: str | None = None,
    telegram_user_id: str | None = None
) -> models.User | None:

    if telegram_user_id is not None:
        return db.query(models.User).filter(
            models.User.telegram_user_id == telegram_user_id
        ).first()

    return db.query(models.User).filter(
        models.User.max_user_id == max_user_id
    ).first()


# Создание пользователя при первой авторизации
def create_user(
    db: Session,
    max_user_id: str | None = None,
    telegram_user_id: str | None = None,
    display_name: str | None = None
) -> models.User:

    user = models.User(
        max_user_id=max_user_id,
        telegram_user_id=telegram_user_id,
        display_name=display_name
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Не удалось создать пользователя"
        )

    return user


# Получение текущего авторизованного пользователя
def get_current_user(
    db: Session = Depends(get_db),
    x_max_init_data: str | None = Header(default=None),
    x_telegram_init_data: str | None = Header(
        default=None,
        alias="X-Telegram-Init-Data"
    )
):
    if x_max_init_data and x_telegram_init_data:
        raise HTTPException(
            status_code=400,
            detail="Используйте только один способ авторизации"
        )

    if not x_max_init_data and not x_telegram_init_data:
        raise HTTPException(
            status_code=401,
            detail="Необходима авторизация через MAX или Telegram"
        )

    try:
        if x_max_init_data:
            platform_user = validate_max_init_data(x_max_init_data)

            user = find_user(
                db,
                max_user_id=str(platform_user["id"])
            )

        else:
            platform_user = validate_telegram_init_data(
                x_telegram_init_data
            )

            user = find_user(
                db,
                telegram_user_id=str(platform_user["id"])
            )

    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Недействительные данные авторизации"
        )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Пользователь не авторизован"
        )

    return user


# Проверка прав администратора
def get_current_admin(
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Недостаточно прав. Требуется роль администратора."
        )

    return current_user


# Авторизация и регистрация через MAX
@router.post("/max")
def authenticate_max(
    db: Session = Depends(get_db),
    x_max_init_data: str | None = Header(default=None)
):
    if not x_max_init_data:
        raise HTTPException(
            status_code=401,
            detail="Данные авторизации MAX отсутствуют"
        )

    try:
        max_user = validate_max_init_data(x_max_init_data)

    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Не удалось проверить авторизацию MAX"
        )

    max_user_id = str(max_user["id"])

    user = find_user(db, max_user_id=max_user_id)

    if user is None:
        user = create_user(
            db,
            max_user_id=max_user_id,
            display_name=build_display_name(max_user)
        )

    return {
        "message": "Авторизация через MAX прошла успешно",
        "user_id": user.id,
        "max_user_id": user.max_user_id,
        "telegram_user_id": user.telegram_user_id,
        "display_name": user.display_name,
        "role": user.role
    }


# Авторизация и регистрация через Telegram
@router.post("/telegram")
def authenticate_telegram(
    db: Session = Depends(get_db),
    x_telegram_init_data: str | None = Header(
        default=None,
        alias="X-Telegram-Init-Data"
    )
):
    if not x_telegram_init_data:
        raise HTTPException(
            status_code=401,
            detail="Данные авторизации Telegram отсутствуют"
        )

    try:
        telegram_user = validate_telegram_init_data(
            x_telegram_init_data
        )

    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Не удалось проверить авторизацию Telegram"
        )

    telegram_user_id = str(telegram_user["id"])

    user = find_user(
        db,
        telegram_user_id=telegram_user_id
    )

    if user is None:
        user = create_user(
            db,
            telegram_user_id=telegram_user_id,
            display_name=build_display_name(telegram_user)
        )

    return {
        "message": "Авторизация через Telegram прошла успешно",
        "user_id": user.id,
        "max_user_id": user.max_user_id,
        "telegram_user_id": user.telegram_user_id,
        "display_name": user.display_name,
        "role": user.role
    }


# Данные текущего пользователя
@router.get("/me")
def get_me(
    current_user: models.User = Depends(get_current_user)
):
    identity_provider = (
        "telegram"
        if current_user.telegram_user_id is not None
        else "max"
    )

    return {
        "user_id": current_user.id,
        "display_name": current_user.display_name,
        "role": current_user.role,
        "identity_provider": identity_provider,
        "max_user_id": current_user.max_user_id,
        "telegram_user_id": current_user.telegram_user_id
    }
