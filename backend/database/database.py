"""Gestion de la base SQLite des articles TechWatch AI."""

import logging
import os
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from sqlalchemy import Column, Integer, String, Text, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, sessionmaker


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

configured_path = os.getenv("SQLITE_DB_PATH", "").strip()

DATABASE_PATH = (
    Path(configured_path).expanduser()
    if configured_path
    else PROJECT_ROOT / "techwatch.db"
)

if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = PROJECT_ROOT / DATABASE_PATH

DATABASE_PATH = DATABASE_PATH.resolve()
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
DATABASE_URL = URL.create("sqlite", database=str(DATABASE_PATH))

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Article(Base):
    """Représente un article collecté depuis un flux RSS."""

    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String, nullable=True)
    link = Column(String, unique=True, nullable=False)
    source = Column(String, nullable=True)
    published = Column(String, nullable=True)
    content = Column(Text, nullable=True)


def initialize_database() -> None:
    """Crée le fichier SQLite et les tables qui n'existent pas encore."""
    try:
        Base.metadata.create_all(bind=engine)
    except SQLAlchemyError:
        logger.exception("Impossible d'initialiser la base de données SQLite")
        raise


def save_articles(articles: Iterable[Dict[str, Optional[str]]]) -> int:
    """Enregistre les nouveaux articles et renvoie le nombre inséré."""
    session = SessionLocal()
    inserted_count = 0
    seen_links = set()

    try:
        for article in articles:
            link = article.get("link")
            if not isinstance(link, str) or not link.strip():
                logger.warning("Article ignoré car son lien est absent ou invalide")
                continue

            link = link.strip()
            if link in seen_links:
                continue
            seen_links.add(link)

            existing_article = session.query(Article).filter_by(link=link).first()
            if existing_article is not None:
                continue

            session.add(
                Article(
                    title=article.get("title"),
                    link=link,
                    source=article.get("source"),
                    published=article.get("published"),
                    content=article.get("content"),
                )
            )
            inserted_count += 1

        session.commit()
        return inserted_count
    except SQLAlchemyError:
        session.rollback()
        logger.exception("Impossible d'enregistrer les articles dans SQLite")
        raise
    finally:
        session.close()


def get_articles() -> List[Article]:
    """Retourne les articles enregistrés, du plus ancien au plus récent."""
    session = SessionLocal()
    try:
        return session.query(Article).order_by(Article.id).all()
    except SQLAlchemyError:
        logger.exception("Impossible de récupérer les articles depuis SQLite")
        raise
    finally:
        session.close()
