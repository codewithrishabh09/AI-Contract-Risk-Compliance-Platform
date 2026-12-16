import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.organization import Organization


class OrganizationRepository:
    @staticmethod
    def get_by_id(
        session: Session,
        organization_id: uuid.UUID,
    ) -> Organization | None:
        statement = select(Organization).where(
            Organization.id == organization_id
        )

        return session.scalar(statement)

    @staticmethod
    def get_by_slug(
        session: Session,
        slug: str,
    ) -> Organization | None:
        statement = select(Organization).where(
            Organization.slug == slug
        )

        return session.scalar(statement)

    @staticmethod
    def create(
        session: Session,
        *,
        name: str,
        slug: str,
        status: str = "ACTIVE",
    ) -> Organization:
        organization = Organization(
            name=name,
            slug=slug,
            status=status,
        )

        session.add(organization)
        session.flush()

        return organization