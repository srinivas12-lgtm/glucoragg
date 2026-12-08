from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import datetime
from sqlalchemy.orm import Session
from app.models import CoachMessage, Meal, GlucoseReading

class CoachProvider(ABC):
    @abstractmethod
    def generate_response(self, user_message: str, context: Dict[str, Any]) -> tuple[str, List[str]]:
        """Returns (response_text, suggestions_list)"""
        pass

class RuleBasedCoachProvider(CoachProvider):
    def generate_response(self, user_message: str, context: Dict[str, Any]) -> tuple[str, List[str]]:
        msg = user_message.lower().strip()
        current_val = context.get("current_glucose", 128.0)
        recent_meal = context.get("recent_meal_name", "your earlier meal")
        recent_meal_time = context.get("recent_meal_time", "8:30 AM")

        # Specific match for the reference question: "Why might my glucose be rising after meals?"
        if "rising" in msg or "meal" in msg or "high" in msg or "why" in msg:
            response = (
                f"Your glucose is likely rising due to the carbohydrates in {recent_meal} "
                f"you had around {recent_meal_time}. This pattern is common for you.\n\n"
                f"Here are a few suggestions:"
            )
            suggestions = [
                "Try a smaller portion size",
                "Add more fiber and protein",
                "Take a short walk after meals"
            ]
            return response, suggestions

        elif "exercise" in msg or "walk" in msg or "workout" in msg:
            response = (
                "Physical activity helps muscles absorb glucose from your bloodstream, "
                "often lowering blood sugar or dampening post-meal spikes.\n\n"
                "Helpful observations for you:"
            )
            suggestions = [
                "A gentle 15-minute walk after meals works wonders",
                "Keep fast-acting carbs on hand during intense workouts",
                "Hydrate before and during exercise"
            ]
            return response, suggestions

        elif "low" in msg or "hypo" in msg or "shaky" in msg:
            response = (
                "If your glucose drops below 70 mg/dL, it is standard practice to treat with fast-acting "
                "carbohydrates (the 15-15 rule). If you feel unwell or confused, seek immediate medical attention."
            )
            suggestions = [
                "Have 15g of fast-acting carbs (juice, glucose tablets)",
                "Rest and re-check in 15 minutes",
                "Avoid overtreating with high-fat foods"
            ]
            return response, suggestions

        elif "sleep" in msg or "night" in msg or "bed" in msg:
            response = (
                "Your nighttime glucose averages around 108 mg/dL with minimal variability. "
                "Eating balanced dinners at least 2 hours before bed supports stable rest."
            )
            suggestions = [
                "Avoid heavy late-night snacking",
                "Check glucose trend arrow before sleeping",
                "Maintain a consistent sleep routine"
            ]
            return response, suggestions

        else:
            response = (
                f"I'm keeping an eye on your continuous glucose stream. Right now you are at {int(current_val)} mg/dL, "
                "which is right in your target zone.\n\n"
                "What would you like to explore next?"
            )
            suggestions = [
                "Why might my glucose be rising after meals?",
                "How does exercise affect my curve?",
                "Tips for stable morning glucose"
            ]
            return response, suggestions


class CoachService:
    def __init__(self, provider: Optional[CoachProvider] = None):
        self.provider = provider or RuleBasedCoachProvider()

    def process_message(self, user_id: int, message_text: str, db: Session) -> Dict[str, Any]:
        # Gather relevant context
        latest_reading = db.query(GlucoseReading).filter(
            GlucoseReading.user_id == user_id
        ).order_by(GlucoseReading.timestamp.desc()).first()
        
        latest_meal = db.query(Meal).filter(
            Meal.user_id == user_id
        ).order_by(Meal.timestamp.desc()).first()

        context = {
            "current_glucose": latest_reading.value if latest_reading else 128.0,
            "recent_meal_name": f"the {latest_meal.name.lower()}" if latest_meal else "the meal",
            "recent_meal_time": latest_meal.timestamp.strftime("%I:%M %p") if latest_meal else "8:30 AM"
        }

        # Save user message
        user_msg = CoachMessage(
            user_id=user_id,
            role="user",
            content=message_text,
            suggestions_data=[]
        )
        db.add(user_msg)

        # Generate response
        reply_text, suggestions = self.provider.generate_response(message_text, context)

        # Save assistant message
        asst_msg = CoachMessage(
            user_id=user_id,
            role="assistant",
            content=reply_text,
            suggestions_data=suggestions
        )
        db.add(asst_msg)
        db.commit()

        return {
            "message": reply_text,
            "suggestions": suggestions,
            "disclaimer": "Demo information only — not medical advice."
        }

    def get_history(self, user_id: int, db: Session) -> List[CoachMessage]:
        return db.query(CoachMessage).filter(
            CoachMessage.user_id == user_id
        ).order_by(CoachMessage.timestamp.asc()).all()

coach_service = CoachService()
