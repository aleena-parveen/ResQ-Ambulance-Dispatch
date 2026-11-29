
import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

load_dotenv()

def create_connection():
    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME")
        )

        if connection.is_connected():
            print("Successfully connected to ambulance_db!")

        return connection

    except Error as e:
        print("Database connection error:", e)
        return None


if __name__ == "__main__":
    connection = create_connection()

    if connection:
        connection.close()
