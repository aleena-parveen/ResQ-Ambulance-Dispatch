
from database import create_connection

connection = create_connection()

if connection:
    cursor = connection.cursor()

    try:
        cursor.execute("""
            ALTER TABLE emergency_requests
            ADD COLUMN trip_distance_km DECIMAL(8,2) DEFAULT 0
        """)

        cursor.execute("""
            ALTER TABLE emergency_requests
            ADD COLUMN estimated_cost DECIMAL(10,2) DEFAULT 0
        """)

        connection.commit()
        print("Cost Predictor database update successful!")

    except Exception as e:
        connection.rollback()
        print("Database update:", e)

    finally:
        cursor.close()
        connection.close()
