"""Insert a small, repeatable SmartLogi demonstration dataset."""

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.enums import Priorite, Role, StatutColis
from app.core.security import hash_password
from app.modules.auth.models import User
from app.modules.clients.models import Client
from app.modules.colis.models import Parcel
from app.modules.destinataires.models import Recipient
from app.modules.historique.models import DeliveryHistory
from app.modules.livreurs.models import Courier
from app.modules.zones.models import Zone

logger = logging.getLogger(__name__)

ZONES = (
    ("Casablanca", "20000"),
    ("Rabat", "10000"),
    ("Marrakech", "40000"),
)

CLIENTS = (
    ("Amal", "Benali", "amal.seed@smartlogi.example", "+212611000001", "1 Rue Atlas"),
    ("Youssef", "Idrissi", "youssef.seed@smartlogi.example", "+212611000002", "2 Rue Atlas"),
    ("Salma", "Alaoui", "salma.seed@smartlogi.example", "+212611000003", "3 Rue Atlas"),
)

RECIPIENTS = (
    ("Nadia", "Farah", "nadia.seed@smartlogi.example", "+212622000001", "10 Rue Atlas"),
    ("Omar", "Kamal", "omar.seed@smartlogi.example", "+212622000002", "20 Rue Atlas"),
    ("Lina", "Safi", "lina.seed@smartlogi.example", "+212622000003", "30 Rue Atlas"),
)

COURIERS = (
    ("Rachid", "Mansour", "+212633000001", "Fourgon"),
    ("Hana", "Saidi", "+212633000002", "Moto"),
    ("Karim", "Nouri", "+212633000003", "Vélo cargo"),
)

PARCELS = (
    (
        "SDMS-SEED-000001",
        "Documents administratifs",
        0.8,
        StatutColis.STORED,
        Priorite.MEDIUM,
        "Casablanca",
        "seed/proofs/SDMS-SEED-000001.png",
        [StatutColis.CREATED, StatutColis.COLLECTED, StatutColis.STORED],
    ),
    (
        "SDMS-SEED-000002",
        "Accessoires de bureau",
        1.4,
        StatutColis.IN_TRANSIT,
        Priorite.HIGH,
        "Rabat",
        None,
        [
            StatutColis.CREATED,
            StatutColis.COLLECTED,
            StatutColis.STORED,
            StatutColis.IN_TRANSIT,
        ],
    ),
    (
        "SDMS-SEED-000003",
        "Livraison réceptionnée",
        2.1,
        StatutColis.DELIVERED,
        Priorite.LOW,
        "Marrakech",
        "seed/proofs/SDMS-SEED-000003.png",
        [
            StatutColis.CREATED,
            StatutColis.COLLECTED,
            StatutColis.STORED,
            StatutColis.IN_TRANSIT,
            StatutColis.OUT_FOR_DELIVERY,
            StatutColis.DELIVERED,
        ],
    ),
)

DEFAULT_USERS = (
    ("manager@smartlogi.example", "SmartLogiManager123!", Role.GESTIONNAIRE),
    ("rachid.mansour@smartlogi.example", "SmartLogiCourier123!", Role.LIVREUR),
    ("amal.benali@smartlogi.example", "SmartLogiClient123!", Role.CLIENT_EXPEDITEUR),
)


def _get_or_create_zone(db: Session, name: str, postal_code: str) -> Zone:
    zone = db.scalar(
        select(Zone).where(or_(Zone.postal_code == postal_code, Zone.name == name))
    )
    if zone is None:
        zone = Zone(name=name, postal_code=postal_code)
        db.add(zone)
        db.flush()
    return zone


def _get_or_create_client(
    db: Session,
    first_name: str,
    last_name: str,
    email: str,
    phone: str,
    address: str,
) -> Client:
    client = db.scalar(select(Client).where(Client.email == email))
    if client is None:
        client = Client(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            address=address,
        )
        db.add(client)
        db.flush()
    return client


def _get_or_create_recipient(
    db: Session,
    first_name: str,
    last_name: str,
    email: str,
    phone: str,
    address: str,
) -> Recipient:
    recipient = db.scalar(select(Recipient).where(Recipient.email == email))
    if recipient is None:
        recipient = Recipient(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            address=address,
        )
        db.add(recipient)
        db.flush()
    return recipient


def _get_or_create_courier(
    db: Session,
    first_name: str,
    last_name: str,
    phone: str,
    vehicle: str,
    zone_id: int,
) -> Courier:
    courier = db.scalar(
        select(Courier).where(
            Courier.phone == phone,
            Courier.first_name == first_name,
            Courier.last_name == last_name,
        )
    )
    if courier is None:
        courier = Courier(
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            vehicle=vehicle,
            zone_id=zone_id,
        )
        db.add(courier)
        db.flush()
    return courier


def _get_or_create_user(
    db: Session,
    email: str,
    password: str,
    role: Role,
    courier_id: int | None = None,
    client_id: int | None = None,
) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            email=email,
            hashed_password=hash_password(password),
            role=role,
            active=True,
            courier_id=courier_id,
            client_id=client_id,
        )
        db.add(user)
        db.flush()
    else:
        if user.courier_id is None and courier_id is not None:
            user.courier_id = courier_id
        if user.client_id is None and client_id is not None:
            user.client_id = client_id
    return user


def seed(db: Session) -> None:
    """Create missing zones, people, parcels, and parcel history rows."""
    zones = [_get_or_create_zone(db, *values) for values in ZONES]
    clients = [_get_or_create_client(db, *values) for values in CLIENTS]
    recipients = [_get_or_create_recipient(db, *values) for values in RECIPIENTS]
    couriers = [
        _get_or_create_courier(db, *values, zone.id)
        for values, zone in zip(COURIERS, zones, strict=True)
    ]
    _get_or_create_user(db, *DEFAULT_USERS[0], client_id=None)
    _get_or_create_user(
        db,
        *DEFAULT_USERS[1],
        courier_id=couriers[0].id,
    )
    _get_or_create_user(
        db,
        *DEFAULT_USERS[2],
        client_id=clients[0].id,
    )

    now = datetime.now(UTC)
    for index, parcel_values in enumerate(PARCELS):
        (
            tracking_number,
            description,
            weight,
            status,
            priority,
            destination_city,
            proof_path,
            history_statuses,
        ) = parcel_values
        parcel = db.scalar(
            select(Parcel).where(Parcel.tracking_number == tracking_number)
        )
        if parcel is not None:
            continue

        zone = zones[index]
        parcel = Parcel(
            tracking_number=tracking_number,
            description=description,
            weight=weight,
            status=status,
            priority=priority,
            destination_city=destination_city,
            courier_id=couriers[index].id,
            client_id=clients[index].id,
            recipient_id=recipients[index].id,
            zone_id=zone.id,
            delivery_proof_path=proof_path,
        )
        db.add(parcel)
        db.flush()

        start = now - timedelta(minutes=len(history_statuses))
        for step, history_status in enumerate(history_statuses):
            db.add(
                DeliveryHistory(
                    parcel_id=parcel.id,
                    status=history_status,
                    changed_at=start + timedelta(minutes=step),
                    comment=(
                        "Preuve de livraison enregistrée."
                        if history_status == StatutColis.DELIVERED
                        else None
                    ),
                )
            )
    db.flush()


def main() -> None:
    """Run the seed in a single transaction."""
    with SessionLocal() as db:
        with db.begin():
            seed(db)
    logger.info("SmartLogi seed data is ready.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
