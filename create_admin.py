import mysql.connector
from werkzeug.security import generate_password_hash
from getpass import getpass
from config import DB_CONFIG

username = input("Enter admin username: ")
email = input("Enter admin email: ")
password = getpass("Enter admin password: ")

hashed_password = generate_password_hash(password)

try:
    connection = mysql.connector.connect(**DB_CONFIG)
    cursor = connection.cursor()

    query = """
    INSERT INTO admin (username, password, email)
    VALUES (%s, %s, %s)
    """

    cursor.execute(query, (username, hashed_password, email))
    connection.commit()

    print("Admin account created successfully!")

    cursor.close()
    connection.close()

except mysql.connector.Error as error:
    print("Error:", error)