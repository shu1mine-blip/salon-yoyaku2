import sqlite3
import datetime

DB_NAME = "salon.db"

class DuplicateBookingError(Exception):
    pass

class DatabaseManager:
    def __init__(self, db_name=DB_NAME):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_name, check_same_thread=False)

    def init_db(self):
        """Initialize the database with the reservations table and indices."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT NOT NULL,
                password TEXT NOT NULL,
                menu TEXT,
                staff TEXT,
                note TEXT,
                status TEXT DEFAULT 'active',
                created_at TEXT
            )
        """)
        # Create a partial unique index to prevent double bookings for active reservations
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_reservations_date_time_active 
            ON reservations (date, time) 
            WHERE status = 'active'
        """)
        conn.commit()
        conn.close()

    def add_reservation(self, data):
        """
        Add a new reservation.
        data: dict containing reservation details
        Raises DuplicateBookingError if the slot is already taken.
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        try:
            # We rely on the unique index to prevent duplicates
            cursor.execute("""
                INSERT INTO reservations (date, time, name, phone, email, password, menu, staff, note, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data['date'],
                data['time'],
                data['name'],
                data['phone'],
                data['email'],
                data['password'],
                data['menu'],
                data['staff'],
                data.get('note', ''),
                'active',
                created_at
            ))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.rollback()
            raise DuplicateBookingError("この時間帯は既に予約されています。")
        finally:
            conn.close()

    def get_reservations(self, date=None, status=None):
        """
        Get reservations, optionally filtered by date and status.
        Returns a list of dictionaries.
        """
        conn = self.get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = "SELECT * FROM reservations"
        params = []
        conditions = []
        
        if date:
            conditions.append("date = ?")
            params.append(date)
        if status:
            conditions.append("status = ?")
            params.append(status)
            
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        query += " ORDER BY date, time"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def cancel_reservation(self, reservation_id):
        """Cancel a reservation by setting status to 'cancelled'."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE reservations SET status = 'cancelled' WHERE id = ?", (reservation_id,))
        conn.commit()
        conn.close()

    def check_availability(self, date, time):
        """
        Check if a slot is available (no active reservation).
        Returns True if available, False otherwise.
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT count(*) FROM reservations 
            WHERE date = ? AND time = ? AND status = 'active'
        """, (date, time))
        count = cursor.fetchone()[0]
        conn.close()
        return count == 0

    def verify_user_reservation(self, email, password):
        """
        Find active reservations for a user with matching email and password.
        Returns list of matching reservations.
        """
        conn = self.get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM reservations 
            WHERE email = ? AND password = ? AND status = 'active'
            ORDER BY date, time
        """, (email, password))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_all_reservations_as_dataframe(self):
        """Get all reservations for admin view (requiring pandas)."""
        import pandas as pd
        conn = self.get_connection()
        df = pd.read_sql_query("SELECT * FROM reservations ORDER BY date DESC, time DESC", conn)
        conn.close()
        return df
