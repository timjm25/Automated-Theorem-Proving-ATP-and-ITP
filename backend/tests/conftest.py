from __future__ import annotations
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from atlas.db.database import Base, get_db
from atlas.main import create_app


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=eng)
    return eng


@pytest.fixture(scope="session")
def SessionLocal(engine):
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db(SessionLocal):
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="session")
def client(engine, SessionLocal):
    app = create_app()
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    # Seed the knowledge graph into the test in-memory DB
    from atlas.knowledge.graph import KnowledgeGraph
    from atlas.knowledge.seed import seed_knowledge_graph
    from atlas.db.models import TheoremNode
    seed_session = SessionLocal()
    try:
        if seed_session.query(TheoremNode).count() == 0:
            g = KnowledgeGraph(db=seed_session)
            seed_knowledge_graph(g)
    finally:
        seed_session.close()

    return TestClient(app)
