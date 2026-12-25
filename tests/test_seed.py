"""Tests for repeatable sample-data seeding."""

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.core.database import Base
from app.core.enums import StatutColis
from app.modules.auth.models import User
from app.modules.clients.models import Client
from app.modules.colis.models import Parcel
from app.modules.destinataires.models import Recipient
from app.modules.historique.models import DeliveryHistory
from app.modules.livreurs.models import Courier
from app.modules.zones.models import Zone
from scripts.seed import seed


def test_seed_is_idempotent_and_includes_delivered_history() -> None:
    """Seeding twice preserves entity counts and the delivered parcel history."""
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        with db.begin():
            seed(db)
        with db.begin():
            seed(db)

        assert db.scalar(select(func.count()).select_from(Zone)) == 3
        assert db.scalar(select(func.count()).select_from(Courier)) == 3
        assert db.scalar(select(func.count()).select_from(Client)) == 3
        assert db.scalar(select(func.count()).select_from(Recipient)) == 3
        assert db.scalar(select(func.count()).select_from(User)) == 3
        assert db.scalar(select(func.count()).select_from(Parcel)) == 3
        assert db.scalar(select(func.count()).select_from(DeliveryHistory)) == 13
        delivered = db.scalar(
            select(Parcel).where(Parcel.status == StatutColis.DELIVERED)
        )
        assert delivered is not None
        assert delivered.delivery_proof_path
        delivered_history = list(
            db.scalars(
                select(DeliveryHistory)
                .where(DeliveryHistory.parcel_id == delivered.id)
                .order_by(DeliveryHistory.changed_at, DeliveryHistory.id)
            )
        )
        assert [entry.status for entry in delivered_history] == [
            StatutColis.CREATED,
            StatutColis.COLLECTED,
            StatutColis.STORED,
            StatutColis.IN_TRANSIT,
            StatutColis.OUT_FOR_DELIVERY,
            StatutColis.DELIVERED,
        ]

    Base.metadata.drop_all(engine)
    engine.dispose()
