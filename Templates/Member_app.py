
# Example MySQL operations for members

# Display members
cursor.execute("""
    SELECT member_id, first_name, last_name, email, phone
    FROM Members
    ORDER BY last_name
""")
members = cursor.fetchall()

# Add a member
cursor.execute("""
    INSERT INTO Members
    (first_name, last_name, email, phone)
    VALUES (%s, %s, %s, %s)
""", (first_name, last_name, email, phone))

# Edit a member
cursor.execute("""
    UPDATE Members
    SET first_name = %s,
        last_name = %s,
        email = %s,
        phone = %s
    WHERE member_id = %s
""", (first_name, last_name, email, phone, member_id))

# Delete a member
cursor.execute("""
    DELETE FROM Members
    WHERE member_id = %s
""", (member_id,))
