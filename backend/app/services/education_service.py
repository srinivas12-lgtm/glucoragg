from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import EducationContent

class EducationService:
    @staticmethod
    def get_articles(db: Session, category: Optional[str] = None) -> List[EducationContent]:
        query = db.query(EducationContent)
        if category and category.lower() != "all":
            query = query.filter(EducationContent.category.ilike(category))
        return query.order_by(EducationContent.is_featured.desc(), EducationContent.id.asc()).all()

    @staticmethod
    def get_article_by_id(article_id: int, db: Session) -> Optional[EducationContent]:
        return db.query(EducationContent).filter(EducationContent.id == article_id).first()

    @staticmethod
    def get_article_by_slug(slug: str, db: Session) -> Optional[EducationContent]:
        return db.query(EducationContent).filter(EducationContent.slug == slug).first()
