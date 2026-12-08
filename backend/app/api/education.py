from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas import EducationArticleOut, EducationArticleDetail
from app.services.education_service import EducationService

router = APIRouter(prefix="/api/education", tags=["Education & Learn"])

@router.get("", response_model=List[EducationArticleOut])
def get_articles(
    category: Optional[str] = Query(default=None, description="Basics, Nutrition, Lifestyle"),
    db: Session = Depends(get_db)
):
    return EducationService.get_articles(db, category=category)

@router.get("/{article_id}", response_model=EducationArticleDetail)
def get_article_by_id(article_id: int, db: Session = Depends(get_db)):
    article = EducationService.get_article_by_id(article_id, db)
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    return article

@router.get("/slug/{slug}", response_model=EducationArticleDetail)
def get_article_by_slug(slug: str, db: Session = Depends(get_db)):
    article = EducationService.get_article_by_slug(slug, db)
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    return article
