from typing import Annotated

from fastapi import APIRouter, Body, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.auth_utils import AuthHelper
from app.crud import UserCrudManager
from app.dependencies import (
    check_user_by_username_or_email,
    session_dependency,
    get_current_user,
)
from app.models import User as UserModel
from app.schemas import CreateUser, JWTTokens, User


router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(check_user_by_username_or_email)],
    response_model=User,
)
async def create_user(session: session_dependency, user: CreateUser):
    user_data = user.model_dump()
    password = user_data.pop("password")
    user_data["hashed_password"] = AuthHelper.password_util.hash(password)

    new_user = UserModel(**user_data)
    await UserCrudManager.add(session, new_user)
    return new_user


@router.post("/token")
async def get_token(
    session: session_dependency,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> JWTTokens:
    user = await AuthHelper.authenticate_user(
        session, form_data.username, form_data.password
    )
    return JWTTokens(
        access_token=AuthHelper.create_token(user, type_="access"),
        refresh_token=AuthHelper.create_token(user, type_="refresh"),
        token_type="bearer",
    )


@router.post("/refresh")
async def refresh_tokens(
    session: session_dependency, refresh_token: Annotated[str, Body(...)]
) -> JWTTokens:
    tokens = await AuthHelper.refresh_tokens(session, refresh_token)
    return JWTTokens(
        access_token=tokens["access"],
        refresh_token=tokens["refresh"],
        token_type="bearer",
    )


@router.get("/me", response_model=User)
async def get_me(user: Annotated[UserModel, Depends(get_current_user)]):
    return user
