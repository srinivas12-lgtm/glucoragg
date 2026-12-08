import datetime
from sqlalchemy.orm import Session
from app.models import (
    User, Profile, Device, GlucoseReading, GlucosePrediction,
    Meal, Activity, Note, Alert, Insight, CoachMessage,
    EducationContent, NotificationPreference, UserSetting
)
from app.services.auth_service import hash_password
from app.services.cgm_service import calculate_trend_and_status

def seed_database(db: Session):
    # Check if demo user already exists
    demo_user = db.query(User).filter(User.email == "alex@gluco.health").first()
    if demo_user:
        return demo_user

    now = datetime.datetime.now(datetime.timezone.utc)

    # 1. Create User Alex
    user = User(
        email="alex@gluco.health",
        hashed_password=hash_password("password123"),
        full_name="Alex",
        is_active=True,
        is_superuser=False,
        created_at=now - datetime.timedelta(days=30)
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # 2. Profile
    profile = Profile(
        user_id=user.id,
        name="Alex",
        age=24,
        weight=68.0,
        height=170.0,
        diabetes_type="Type 1",
        timezone="UTC",
        bio="Small Steps, Big Progress",
        avatar_type="blue_blob",
        created_at=now - datetime.timedelta(days=30)
    )
    db.add(profile)

    # 3. Settings & Notification Preferences
    settings = UserSetting(
        user_id=user.id,
        unit="mg/dL",
        forecast_horizon=60,
        target_low=70.0,
        target_high=180.0,
        high_alert_threshold=180.0,
        low_alert_threshold=70.0,
        sound_and_haptics=True,
        theme="light",
        language="English"
    )
    db.add(settings)

    notifs = NotificationPreference(
        user_id=user.id,
        urgent_low_alert=True,
        high_alert=True,
        predicted_alerts=True,
        sound_enabled=True,
        haptics_enabled=True,
        email_reports=False
    )
    db.add(notifs)

    # 4. Devices
    dev_dexcom = Device(
        user_id=user.id,
        provider="Dexcom",
        device_name="Dexcom G7",
        serial_number="DX-8829-G7",
        is_connected=True,
        battery_level=95,
        last_sync_at=now
    )
    dev_libre = Device(
        user_id=user.id,
        provider="FreeStyle Libre",
        device_name="FreeStyle Libre 3",
        serial_number="FL-3301-L3",
        is_connected=False,
        battery_level=0,
        last_sync_at=now - datetime.timedelta(days=5)
    )
    dev_xdrip = Device(
        user_id=user.id,
        provider="Other (via xDrip)",
        device_name="xDrip+ / Nightscout Bridge",
        serial_number="XDRIP-CUSTOM-01",
        is_connected=False,
        battery_level=0,
        last_sync_at=None
    )
    db.add_all([dev_dexcom, dev_libre, dev_xdrip])
    db.commit()

    # 5. Glucose readings (Last 24 hours of 5-min intervals)
    # Target current reading: 128.0 mg/dL, stable, in_range
    readings = []
    # 288 points in 24 hours (1 every 5 minutes)
    for i in range(288, -1, -1):
        ts = now - datetime.timedelta(minutes=i * 5)
        # Recent points approaching current value 128
        if i == 0:
            val = 128.0
        elif i == 1:
            val = 126.0
        elif i == 2:
            val = 124.0
        elif i == 3:
            val = 122.0
        elif i == 4:
            val = 120.0
        else:
            # Synthetic circadian curve with breakfast, lunch, and dinner bumps
            hours_ago = (i * 5) / 60.0
            # Morning bump around 8am (if now is ~12pm, 4 hours ago)
            base = 115.0 + 20.0 * (((i % 72) - 36) / 36.0) ** 2
            val = round(max(75.0, min(175.0, base + (i % 5) * 1.5)), 1)
            
        trend, status = calculate_trend_and_status(val, val - 0.5)
        readings.append(GlucoseReading(
            user_id=user.id,
            device_id=dev_dexcom.id,
            value=val,
            unit="mg/dL",
            timestamp=ts,
            trend="stable" if i == 0 else trend,
            status=status,
            source="mock_dexcom"
        ))
    db.add_all(readings)

    # 6. Meals (matching Screen 08)
    today_midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    meals = [
        Meal(
            user_id=user.id,
            name="Oats",
            portion="1 bowl (50g)",
            carbohydrates=45.0,
            calories=220.0,
            timestamp=today_midnight + datetime.timedelta(hours=8, minutes=30),
            notes="Rolled oats with chia seeds and almond milk"
        ),
        Meal(
            user_id=user.id,
            name="Banana",
            portion="1 medium",
            carbohydrates=27.0,
            calories=105.0,
            timestamp=today_midnight + datetime.timedelta(hours=12, minutes=15),
            notes="Pre-workout snack"
        ),
        Meal(
            user_id=user.id,
            name="Chicken Rice",
            portion="1 serving",
            carbohydrates=55.0,
            calories=540.0,
            timestamp=today_midnight + datetime.timedelta(hours=13, minutes=45),
            notes="Grilled chicken breast with steamed jasmine rice and greens"
        ),
        Meal(
            user_id=user.id,
            name="Coffee (Black)",
            portion="1 cup",
            carbohydrates=1.0,
            calories=5.0,
            timestamp=today_midnight + datetime.timedelta(hours=16, minutes=20),
            notes="Americano"
        )
    ]
    db.add_all(meals)

    # 7. Activities
    activities = [
        Activity(
            user_id=user.id,
            type="Morning Walk",
            duration_minutes=25,
            intensity="low",
            timestamp=today_midnight + datetime.timedelta(hours=9, minutes=0),
            calories_burned=85.0
        ),
        Activity(
            user_id=user.id,
            type="Brisk Jog",
            duration_minutes=35,
            intensity="high",
            timestamp=today_midnight + datetime.timedelta(hours=17, minutes=30),
            calories_burned=260.0
        )
    ]
    db.add_all(activities)

    # 8. Alerts (matching Screen 07)
    alerts = [
        Alert(
            user_id=user.id,
            type="predicted_high",
            title="Predicted High Glucose",
            message="Your glucose may reach 169 mg/dL in 60 minutes.",
            value=128.0,
            predicted_value=169.0,
            horizon_minutes=60,
            is_read=False,
            timestamp=today_midnight + datetime.timedelta(hours=9, minutes=41)
        ),
        Alert(
            user_id=user.id,
            type="back_in_range",
            title="Back in Range",
            message="Your glucose is within your target range.",
            value=118.0,
            predicted_value=120.0,
            horizon_minutes=0,
            is_read=True,
            timestamp=today_midnight + datetime.timedelta(hours=7, minutes=12)
        ),
        Alert(
            user_id=user.id,
            type="low",
            title="Low Glucose Alert",
            message="Your glucose dropped below 70 mg/dL.",
            value=68.0,
            predicted_value=66.0,
            horizon_minutes=0,
            is_read=True,
            timestamp=today_midnight - datetime.timedelta(hours=1, minutes=57)  # Yesterday 11:03 PM
        )
    ]
    db.add_all(alerts)

    # 9. Insights (matching Screen 06)
    insights = [
        Insight(
            user_id=user.id,
            title="Higher after meals",
            description="+40 mg/dL on average",
            category="meal",
            severity="info",
            delta_value=40.0,
            timestamp=now - datetime.timedelta(hours=3)
        ),
        Insight(
            user_id=user.id,
            title="Lower during sleep",
            description="-20 mg/dL on average",
            category="sleep",
            severity="info",
            delta_value=-20.0,
            timestamp=now - datetime.timedelta(hours=8)
        ),
        Insight(
            user_id=user.id,
            title="Rises with high-carb meals",
            description="Carbohydrate spikes observed around lunch and dinner",
            category="meal",
            severity="warning",
            delta_value=35.0,
            timestamp=now - datetime.timedelta(days=1)
        ),
        Insight(
            user_id=user.id,
            title="More stable on active days",
            description="Time in range increases by 14% on days with 30+ min exercise",
            category="activity",
            severity="success",
            delta_value=14.0,
            timestamp=now - datetime.timedelta(days=2)
        )
    ]
    db.add_all(insights)

    # 10. Coach Messages (matching Screen 09)
    coach_msgs = [
        CoachMessage(
            user_id=user.id,
            role="user",
            content="Why might my glucose be rising after meals?",
            suggestions_data=[],
            timestamp=today_midnight + datetime.timedelta(hours=10, minutes=15)
        ),
        CoachMessage(
            user_id=user.id,
            role="assistant",
            content=(
                "Your glucose is likely rising due to the carbohydrates in the meal you had around 8:30 AM. "
                "This pattern is common for you.\n\n"
                "Here are a few suggestions:"
            ),
            suggestions_data=[
                "Try a smaller portion size",
                "Add more fiber and protein",
                "Take a short walk after meals"
            ],
            timestamp=today_midnight + datetime.timedelta(hours=10, minutes=16)
        )
    ]
    db.add_all(coach_msgs)

    # 11. Education Articles (matching Screen 10)
    edu_articles = [
        EducationContent(
            title="Understanding Glucose Levels",
            slug="understanding-glucose-levels",
            category="Basics",
            summary="A simple guide",
            content=(
                "Blood glucose is the primary source of energy for your body's cells. "
                "For individuals monitoring with a CGM, maintaining time in target range (70–180 mg/dL) "
                "is the golden standard for both short-term vitality and long-term metabolic health.\n\n"
                "Key Glucose Thresholds:\n"
                "• Target Range: 70 – 180 mg/dL\n"
                "• Hypoglycemia (Low): Below 70 mg/dL\n"
                "• Severe Low: Below 54 mg/dL\n"
                "• Hyperglycemia (High): Above 180 mg/dL\n\n"
                "Continuously tracking trends empowers you to act before extremes happen."
            ),
            read_time_minutes=3,
            image_badge="gauge",
            is_featured=True
        ),
        EducationContent(
            title="How Food Affects You",
            slug="how-food-affects-you",
            category="Nutrition",
            summary="Learn more",
            content=(
                "Every macronutrient affects your glycemic curve differently. "
                "Simple carbohydrates convert rapidly into bloodstream glucose, causing sharp peaks.\n\n"
                "Balancing Strategies:\n"
                "• Pair carbohydrates with dietary fat, fiber, and lean protein\n"
                "• Order of eating: vegetables and protein first, starches last\n"
                "• Monitor portion sizes of refined starches"
            ),
            read_time_minutes=4,
            image_badge="bowl",
            is_featured=True
        ),
        EducationContent(
            title="Exercise & Glucose",
            slug="exercise-and-glucose",
            category="Lifestyle",
            summary="Stay active",
            content=(
                "Skeletal muscle contraction stimulates GLUT4 transporter translocation independently of insulin. "
                "This means physical movement directly cleanses excess glucose from circulation.\n\n"
                "Benefits:\n"
                "• Post-meal 15-minute walks reduce peak spikes by 25–40%\n"
                "• Resistance training enhances long-term insulin sensitivity\n"
                "• High-intensity training may temporarily raise glucose before a steady drop"
            ),
            read_time_minutes=3,
            image_badge="shoe",
            is_featured=True
        ),
        EducationContent(
            title="Better Sleep Better Control",
            slug="better-sleep-better-control",
            category="Lifestyle",
            summary="Improve rest",
            content=(
                "Sleep deprivation increases circulating cortisol and growth hormone, inducing temporary morning insulin resistance. "
                "Aim for 7 to 9 hours of uninterrupted sleep in a cool, dark room to optimize overnight glucose stability."
            ),
            read_time_minutes=4,
            image_badge="pillow",
            is_featured=False
        )
    ]
    db.add_all(edu_articles)

    db.commit()
    print("Database successfully seeded with demo user Alex and realistic dataset.")
    return user
