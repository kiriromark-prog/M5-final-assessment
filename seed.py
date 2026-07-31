#!/usr/bin/env python3 

from datetime import date

from database import engine, Base, SessionLocal
from models import User, Case, Evidence, CaseEvidence


def seed_data():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    print('Clearing existing data...')
    db.query(CaseEvidence).delete()
    db.query(Evidence).delete()
    db.query(Case).delete()
    db.query(User).delete()
    db.commit()

    print('Seeding users...')
    alex = User(name='Alex Rivera', badge_number='B-1001', email='alex.rivera@casevault.test')
    alex.set_password('password123')

    jordan = User(name='Jordan Blake', badge_number='B-1002', email='jordan.blake@casevault.test')
    jordan.set_password('password123')

    db.add_all([alex, jordan])
    db.commit()

    print('Seeding cases...')
    case1 = Case(
        case_number='CV-1001',
        title='Warehouse Break-In',
        crime_type='Burglary',
        status='Open',
        opened_date=date(2026, 7, 10),
        lead_investigator=alex.name,
    )
    case2 = Case(
        case_number='CV-1002',
        title='Downtown Vandalism',
        crime_type='Vandalism',
        status='Under Investigation',
        opened_date=date(2026, 7, 18),
        lead_investigator=jordan.name,
    )
    case3 = Case(
        case_number='CV-1003',
        title='Missing Shipment',
        crime_type='Theft',
        status='Closed',
        opened_date=date(2026, 6, 30),
        lead_investigator=alex.name,
    )

    db.add_all([case1, case2, case3])
    db.commit()

    print('Seeding evidence...')
    padlock = Evidence(
        name='Broken Padlock',
        evidence_type='Physical',
        description='Cut padlock found at the rear entrance.',
        secured=True,
    )
    graffiti_photo = Evidence(
        name='Graffiti Photo',
        evidence_type='Photographic',
        description='Photo of tagging on the storefront wall.',
        secured=True,
    )
    manifest = Evidence(
        name='Shipping Manifest',
        evidence_type='Document',
        description='Manifest showing the missing pallet was logged out.',
        secured=True,
    )

    db.add_all([padlock, graffiti_photo, manifest])
    db.commit()

    print('Linking evidence to cases...')
    associations = [
        CaseEvidence(
            case_id=case1.id, evidence_id=padlock.id,
            importance='High', found_location='Rear entrance',
            confidence_score=90, collected_date=date(2026, 7, 10),
        ),
        CaseEvidence(
            case_id=case2.id, evidence_id=graffiti_photo.id,
            importance='Medium', found_location='Storefront wall',
            confidence_score=75, collected_date=date(2026, 7, 18),
        ),
        CaseEvidence(
            case_id=case3.id, evidence_id=manifest.id,
            importance='Critical', found_location='Warehouse office',
            confidence_score=95, collected_date=date(2026, 6, 30),
        ),
    ]
    db.add_all(associations)
    db.commit()

    print('Done seeding!')
    print('Demo logins:')
    print('  badge B-1001 / password123  (Alex Rivera)')
    print('  badge B-1002 / password123  (Jordan Blake)')


if __name__ == '__main__':
    seed_data()