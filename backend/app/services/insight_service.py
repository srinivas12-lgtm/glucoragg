import datetime
import math
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models import Insight, GlucoseReading, Meal, Activity, UserSetting


def _ensure_utc(ts: Optional[datetime.datetime]) -> Optional[datetime.datetime]:
    if ts is None:
        return None
    if ts.tzinfo is None:
        return ts.replace(tzinfo=datetime.timezone.utc)
    return ts.astimezone(datetime.timezone.utc)


class InsightService:
    @staticmethod
    def get_insights(user_id: int, db: Session, category: Optional[str] = None) -> List[Insight]:
        query = db.query(Insight).filter(Insight.user_id == user_id)
        if category and category.lower() != "all":
            c = category.lower()
            if c in ["trends", "trend"]:
                query = query.filter(Insight.category.in_(["trend", "daily"]))
            elif c in ["patterns", "pattern"]:
                query = query.filter(Insight.category.in_(["meal", "sleep", "pattern"]))
            elif c in ["lifestyle"]:
                query = query.filter(Insight.category.in_(["activity", "lifestyle", "nutrition"]))

        return query.order_by(desc(Insight.timestamp)).all()

    @staticmethod
    def generate_and_update_insights(user_id: int, db: Session) -> List[Insight]:
        """
        Recompute insights directly from the patient's actual GlucoseReading,
        Meal, Activity, and UserSetting records. Never invents fake metrics.
        """
        now = datetime.datetime.now(datetime.timezone.utc)

        settings = db.query(UserSetting).filter(UserSetting.user_id == user_id).first()
        low_thresh = float(settings.target_low) if settings else 70.0
        high_thresh = float(settings.target_high) if settings else 180.0

        readings = (
            db.query(GlucoseReading)
            .filter(GlucoseReading.user_id == user_id)
            .order_by(GlucoseReading.timestamp.asc())
            .all()
        )
        meals = (
            db.query(Meal)
            .filter(Meal.user_id == user_id)
            .order_by(Meal.timestamp.desc())
            .all()
        )
        activities = (
            db.query(Activity)
            .filter(Activity.user_id == user_id)
            .order_by(Activity.timestamp.desc())
            .all()
        )

        computed: List[Insight] = []

        if readings:
            values = [float(r.value) for r in readings if r.value is not None]
            total = len(values)
            mean_val = sum(values) / total
            in_range_pct = (sum(1 for v in values if low_thresh <= v <= high_thresh) / total) * 100.0
            high_count = sum(1 for v in values if v > high_thresh)
            low_count = sum(1 for v in values if v < low_thresh)
            std_dev = math.sqrt(sum((v - mean_val) ** 2 for v in values) / total)

            # 1. Trend: Time in Range & Mean Glucose
            computed.append(
                Insight(
                    user_id=user_id,
                    title=f"{in_range_pct:.1f}% Time in Target Range",
                    description=f"Mean {mean_val:.1f} mg/dL across {total} reading(s) (target {int(low_thresh)}–{int(high_thresh)} mg/dL).",
                    category="trend",
                    severity="success" if in_range_pct >= 70.0 else "warning",
                    delta_value=round(in_range_pct, 1),
                    timestamp=now - datetime.timedelta(minutes=5),
                )
            )

            # 2. Trend: Glycemic Variability / Extremes
            computed.append(
                Insight(
                    user_id=user_id,
                    title="Glucose Variability & Extremes",
                    description=f"SD ±{std_dev:.1f} mg/dL • {high_count} high reading(s), {low_count} low reading(s) recorded.",
                    category="daily",
                    severity="warning" if (high_count + low_count) > 0 else "info",
                    delta_value=round(std_dev, 1),
                    timestamp=now - datetime.timedelta(minutes=10),
                )
            )

            # 3. Pattern: Post-meal vs Pre-meal/Overall
            after_meal_vals = [float(r.value) for r in readings if r.context == "after_meal"]
            fasting_vals = [float(r.value) for r in readings if r.context in ("fasting", "before_meal")]

            if not after_meal_vals and meals:
                # Match readings 30-120 min after logged meals
                for m in meals:
                    mts = _ensure_utc(m.timestamp)
                    if not mts:
                        continue
                    for r in readings:
                        rts = _ensure_utc(r.timestamp)
                        if not rts:
                            continue
                        diff_min = (rts - mts).total_seconds() / 60.0
                        if 30.0 <= diff_min <= 120.0:
                            after_meal_vals.append(float(r.value))

            if after_meal_vals:
                baseline_mean = (sum(fasting_vals) / len(fasting_vals)) if fasting_vals else mean_val
                post_mean = sum(after_meal_vals) / len(after_meal_vals)
                delta = post_mean - baseline_mean
                sign = "+" if delta >= 0 else ""
                computed.append(
                    Insight(
                        user_id=user_id,
                        title="Higher after meals" if delta >= 0 else "Steady after meals",
                        description=f"({sign}{delta:.1f} mg/dL vs baseline across {len(after_meal_vals)} post-meal reading(s))",
                        category="meal",
                        severity="warning" if delta > 40.0 else "info",
                        delta_value=round(delta, 1),
                        timestamp=now - datetime.timedelta(minutes=15),
                    )
                )

            # 4. Pattern: Overnight / Sleep (00:00 - 06:00 UTC or bedtime)
            night_vals = []
            day_vals = []
            for r in readings:
                rts = _ensure_utc(r.timestamp)
                if r.context == "bedtime" or (rts and 0 <= rts.hour < 6):
                    night_vals.append(float(r.value))
                else:
                    day_vals.append(float(r.value))

            if night_vals and day_vals:
                night_delta = (sum(night_vals) / len(night_vals)) - (sum(day_vals) / len(day_vals))
                sign = "+" if night_delta >= 0 else ""
                computed.append(
                    Insight(
                        user_id=user_id,
                        title="Lower during sleep" if night_delta < 0 else "Higher during sleep",
                        description=f"({sign}{night_delta:.1f} mg/dL overnight vs daytime across {len(night_vals)} reading(s))",
                        category="sleep",
                        severity="info",
                        delta_value=round(night_delta, 1),
                        timestamp=now - datetime.timedelta(minutes=20),
                    )
                )
        else:
            computed.append(
                Insight(
                    user_id=user_id,
                    title="Awaiting Glucose Readings",
                    description="Enter manual readings or import a PDF report to generate personalized trends.",
                    category="trend",
                    severity="info",
                    delta_value=0.0,
                    timestamp=now,
                )
            )

        # 5. Pattern / Nutrition: Logged Meals summary
        if meals:
            carbs_list = [float(m.carbohydrates) for m in meals if m.carbohydrates is not None]
            high_carb = [m for m in meals if (m.carbohydrates or 0) >= 40]
            avg_carbs = (sum(carbs_list) / len(carbs_list)) if carbs_list else 0.0
            computed.append(
                Insight(
                    user_id=user_id,
                    title=f"{len(meals)} Meal(s) Logged ({len(high_carb)} High-Carb)",
                    description=f"Average {avg_carbs:.1f}g carbohydrates per logged meal.",
                    category="meal",
                    severity="warning" if len(high_carb) > 0 else "info",
                    delta_value=round(avg_carbs, 1),
                    timestamp=now - datetime.timedelta(minutes=25),
                )
            )

        # 6. Lifestyle: Logged Activities summary
        if activities:
            total_mins = sum(int(a.duration_minutes or 0) for a in activities)
            computed.append(
                Insight(
                    user_id=user_id,
                    title=f"{total_mins} min Physical Activity Logged",
                    description=f"Across {len(activities)} session(s). Regular movement supports insulin sensitivity.",
                    category="activity",
                    severity="success",
                    delta_value=float(total_mins),
                    timestamp=now - datetime.timedelta(minutes=30),
                )
            )
        else:
            computed.append(
                Insight(
                    user_id=user_id,
                    title="Log Activity for Lifestyle Insights",
                    description="No exercise sessions logged yet. Add walks or workouts in Log to track impact.",
                    category="activity",
                    severity="info",
                    delta_value=0.0,
                    timestamp=now - datetime.timedelta(minutes=30),
                )
            )

        # Replace stored computed insights for this user with fresh patient-data insights
        db.query(Insight).filter(Insight.user_id == user_id).delete()
        db.add_all(computed)
        db.commit()
        for ins in computed:
            db.refresh(ins)
        return computed
