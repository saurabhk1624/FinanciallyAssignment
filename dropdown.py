from database import get_db_connection
from enum import Enum

def get_dropdown_id_if_exists(value: str) -> int | None:
    """
    Check if a dropdown entry exists by value (anywhere in hierarchy).
    Does NOT create new entries.
    
    Args:
        value (str): Dropdown value to search.
    
    Returns:
        int | None: The dropdown ID if found, otherwise None.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id FROM dropdown WHERE value = %s LIMIT 1",
            (value,)
        )
        row = cursor.fetchone()
        return row[0] if row else None
    finally:
        cursor.close()
        conn.close()


def get_or_create_dropdown_id(value: str, parent_value: str) -> int:
    """Get or create dropdown ID under given parent."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Ensure parent exists
        cursor.execute("SELECT id FROM dropdown WHERE value=%s", (parent_value,))
        parent_row = cursor.fetchone()
        if parent_row:
            parent_id = parent_row[0]
        else:
            cursor.execute("INSERT INTO dropdown (value, parent_id) VALUES (%s, NULL)", (parent_value,))
            conn.commit()
            parent_id = cursor.lastrowid

        # Check if child exists
        cursor.execute("SELECT id FROM dropdown WHERE value=%s AND parent_id=%s", (value, parent_id))
        row = cursor.fetchone()
        if row:
            return row[0]

        # Create new
        cursor.execute("INSERT INTO dropdown (value, parent_id) VALUES (%s, %s)", (value, parent_id))
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()


class YearEnum(Enum):
    YEAR_2024 = 1
    YEAR_2025 = 2

    @classmethod
    def from_year(cls, year: int):
        """Convert real year (e.g., 2024) to ID (e.g., 1)"""
        mapping = {2024: cls.YEAR_2024, 2025: cls.YEAR_2025}
        return mapping.get(int(year))

    @classmethod
    def to_year(cls, year_id: int):
        """Convert ID (e.g., 1) back to real year (e.g., 2024)"""
        reverse_mapping = {cls.YEAR_2024.value: 2024, cls.YEAR_2025.value: 2025}
        return reverse_mapping.get(int(year_id), year_id)
