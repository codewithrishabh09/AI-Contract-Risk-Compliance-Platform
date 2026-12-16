import re
import uuid

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security.jwt_handler import create_access_token
from app.core.security.password import hash_password, verify_password
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.user_repository import UserRepository


class AuthServiceError(Exception):
    """Base exception for authentication service errors."""


class InvalidCredentialsError(AuthServiceError):
    """Raised when authentication credentials are invalid."""


class UserAlreadyExistsError(AuthServiceError):
    """Raised when a user already exists."""


class OrganizationNotFoundError(AuthServiceError):
    """Raised when the requested organization does not exist."""


class AuthService:
    @staticmethod
    def _generate_slug(
        session: Session,
        organization_name: str,
    ) -> str:
        normalized = organization_name.strip().lower()

        slug = re.sub(
            r"[^a-z0-9]+",
            "-",
            normalized,
        ).strip("-")

        if not slug:
            slug = "organization"

        base_slug = slug
        counter = 2

        while OrganizationRepository.get_by_slug(
            session,
            slug,
        ):
            slug = f"{base_slug}-{counter}"
            counter += 1

        return slug

    @staticmethod
    def register_user(
        session: Session,
        *,
        organization_name: str,
        email: str,
        password: str,
        full_name: str,
    ):
        normalized_email = email.strip().lower()
        normalized_name = full_name.strip()
        normalized_organization_name = organization_name.strip()

        if not normalized_name:
            raise ValueError("Full name cannot be empty.")

        if not normalized_organization_name:
            raise ValueError("Organization name cannot be empty.")

        if UserRepository.get_by_email(
            session,
            normalized_email,
        ):
            raise UserAlreadyExistsError(
                "A user with this email already exists."
            )

        password_hash = hash_password(password)

        try:
            organization_slug = AuthService._generate_slug(
                session,
                normalized_organization_name,
            )

            organization = OrganizationRepository.create(
                session,
                name=normalized_organization_name,
                slug=organization_slug,
                status="ACTIVE",
            )

            user = UserRepository.create(
                session,
                organization_id=organization.id,
                email=normalized_email,
                password_hash=password_hash,
                full_name=normalized_name,
                role="ORG_ADMIN",
                status="ACTIVE",
            )

            session.commit()
            session.refresh(user)

            return user

        except IntegrityError as exc:
            session.rollback()
            raise UserAlreadyExistsError(
                "Unable to create account. The email or organization "
                "information may already exist."
            ) from exc

        except SQLAlchemyError:
            session.rollback()
            raise

    @staticmethod
    def login(
        session: Session,
        *,
        email: str,
        password: str,
    ) -> str:
        normalized_email = email.strip().lower()

        user = UserRepository.get_by_email(
            session,
            normalized_email,
        )

        if user is None:
            raise InvalidCredentialsError(
                "Invalid email or password."
            )

        if user.status != "ACTIVE":
            raise InvalidCredentialsError(
                "Invalid email or password."
            )

        if not verify_password(
            password,
            user.password_hash,
        ):
            raise InvalidCredentialsError(
                "Invalid email or password."
            )

        return create_access_token(
            user_id=user.id,
            organization_id=user.organization_id,
        )