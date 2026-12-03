from database import get_connection

connection = get_connection()

if connection:
    cursor = connection.cursor()
    cursor.execute("SHOW TABLES")
    print("Tables:", cursor.fetchall())

    cursor.close()
    connection.close()