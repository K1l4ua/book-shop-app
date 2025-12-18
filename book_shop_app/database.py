import mysql.connector as sql
from mysql.connector import Error

db_config = {
    'host': "localhost",
    'user': "root",
    'password': "root",
    'database': "bookshop"
}

def get_connection():
    try:
        # First connect without database to ensure it exists
        con = sql.connect(host=db_config['host'], user=db_config['user'], password=db_config['password'])
        cursor = con.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_config['database']}")
        con.close()
        
        # Now connect to the database
        con = sql.connect(**db_config)
        return con
    except Error as err:
        print(f"Error connecting to MySQL: {err}")
        return None

def init_db():
    con = get_connection()
    if not con:
        return
    cursor = con.cursor()
    
    # books table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS books (
        book_id INT PRIMARY KEY,
        title VARCHAR(100),
        author VARCHAR(100),
        no_of_copies INT,
        price FLOAT
    )
    """)

    # users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(100) UNIQUE NOT NULL,
        password VARCHAR(100) NOT NULL
    )
    """)

    # user_details table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_details (
        detail_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT UNIQUE,
        full_name VARCHAR(100) NOT NULL,
        address VARCHAR(255) NOT NULL,
        city VARCHAR(100) NOT NULL,
        state VARCHAR(100) NOT NULL,
        country VARCHAR(100) NOT NULL,
        phone VARCHAR(20) NOT NULL,
        gmail VARCHAR(100) NOT NULL,
        pincode VARCHAR(10) NULL,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
    """)

    # cart table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cart (
        cart_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        book_id INT,
        quantity INT,
        FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE,
        FOREIGN KEY(book_id) REFERENCES books(book_id) ON DELETE CASCADE
    )
    """)

    # orders table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        order_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        total_price FLOAT,
        order_date DATETIME,
        FOREIGN KEY(user_id) REFERENCES users(user_id)
    )
    """)

    # order_items table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS order_items (
        order_item_id INT AUTO_INCREMENT PRIMARY KEY,
        order_id INT,
        book_id INT,
        quantity INT,
        price_at_purchase FLOAT,
        FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
        FOREIGN KEY(book_id) REFERENCES books(book_id)
    )
    """)
    
    con.commit()
    con.close()
    print("Database initialized.")

# --- Data Access Methods ---

def get_all_books():
    con = get_connection()
    cursor = con.cursor(dictionary=True) # Dictionary cursor for easier access
    cursor.execute("SELECT * FROM books")
    books = cursor.fetchall()
    con.close()
    return books

def get_book_by_id(book_id):
    con = get_connection()
    cursor = con.cursor(dictionary=True)
    cursor.execute("SELECT * FROM books WHERE book_id = %s", (book_id,))
    book = cursor.fetchone()
    con.close()
    return book

def search_books(query):
    con = get_connection()
    cursor = con.cursor(dictionary=True)
    cursor.execute("SELECT * FROM books WHERE title LIKE %s", ('%' + query + '%',))
    books = cursor.fetchall()
    con.close()
    return books

def verify_user(username, password):
    con = get_connection()
    cursor = con.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s", (username, password))
    user = cursor.fetchone()
    con.close()
    return user

def create_user(username, password, details):
    con = get_connection()
    cursor = con.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, password))
        user_id = cursor.lastrowid
        
        cursor.execute("""
            INSERT INTO user_details
                (user_id, full_name, address, city, state, country, phone, gmail, pincode)
            VALUES
                (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (user_id, details['full_name'], details['address'], details['city'], 
              details['state'], details['country'], details['phone'], 
              details['gmail'], details.get('pincode')))
        
        con.commit()
        return True, "Registration successful"
    except sql.Error as err:
        con.rollback()
        if err.errno == 1062:
            return False, "Username already taken"
        return False, str(err)
    finally:
        con.close()

def add_to_cart_db(user_id, book_id, quantity):
    con = get_connection()
    cursor = con.cursor()
    try:
        # Check availability
        cursor.execute("SELECT * FROM books WHERE book_id = %s", (book_id,))
        book = cursor.fetchone() # returns tuple since no dictionary=True
        # schema: 0:id, 1:title, 2:author, 3:copies, 4:price
        if not book: return False, "Book not found"
        available = book[3]

        cursor.execute("SELECT * FROM cart WHERE user_id = %s AND book_id = %s", (user_id, book_id))
        cart_item = cursor.fetchone()
        
        current_qty = cart_item[3] if cart_item else 0
        
        if current_qty + quantity > available:
            return False, f"Not enough stock. Available: {available}"
        
        if cart_item:
            cursor.execute("UPDATE cart SET quantity = %s WHERE cart_id = %s", (current_qty + quantity, cart_item[0]))
        else:
            cursor.execute("INSERT INTO cart (user_id, book_id, quantity) VALUES (%s, %s, %s)", (user_id, book_id, quantity))
            
        con.commit()
        return True, "Added to cart"
    except Exception as e:
        return False, str(e)
    finally:
        con.close()

def get_user_cart(user_id):
    con = get_connection()
    cursor = con.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.cart_id, c.quantity, b.title, b.author, b.price, b.book_id, (c.quantity * b.price) as subtotal
        FROM cart c
        JOIN books b ON c.book_id = b.book_id
        WHERE c.user_id = %s
    """, (user_id,))
    items = cursor.fetchall()
    con.close()
    return items

def remove_from_cart_db(cart_id, user_id):
    con = get_connection()
    cursor = con.cursor()
    cursor.execute("DELETE FROM cart WHERE cart_id = %s AND user_id = %s", (cart_id, user_id))
    con.commit()
    con.close()

def process_checkout(user_id, total_price):
    con = get_connection()
    cursor = con.cursor()
    try:
        # Get cart items
        cursor.execute("SELECT book_id, quantity FROM cart WHERE user_id = %s", (user_id,))
        cart_items = cursor.fetchall()
        
        if not cart_items:
            return False, "Cart is empty"

        # Create Order
        cursor.execute("INSERT INTO orders (user_id, total_price, order_date) VALUES (%s, %s, NOW())", (user_id, total_price))
        order_id = cursor.lastrowid
        
        # Move items and update stock
        for book_id, qty in cart_items:
            # Check stock again (race condition minimal handling)
            cursor.execute("SELECT no_of_copies, price FROM books WHERE book_id = %s", (book_id,))
            book = cursor.fetchone()
            if not book or book[0] < qty:
                raise Exception(f"Item {book_id} went out of stock")
            
            cursor.execute("UPDATE books SET no_of_copies = no_of_copies - %s WHERE book_id = %s", (qty, book_id))
            cursor.execute("INSERT INTO order_items (order_id, book_id, quantity, price_at_purchase) VALUES (%s, %s, %s, %s)", (order_id, book_id, qty, book[1]))
            
        # Clear cart
        cursor.execute("DELETE FROM cart WHERE user_id = %s", (user_id,))
        
        con.commit()
        return True, order_id
    except Exception as e:
        con.rollback()
        return False, str(e)
    finally:
        con.close()

# --- ADMIN FUNCTIONS ---

def add_new_book(book_id, title, author, copies, price):
    con = get_connection()
    cursor = con.cursor()
    try:
        cursor.execute("INSERT INTO books VALUES (%s, %s, %s, %s, %s)", (book_id, title, author, copies, price))
        con.commit()
        return True, "Book added"
    except sql.Error as err:
        return False, str(err)
    finally:
        con.close()

def delete_book_db(book_id):
    con = get_connection()
    cursor = con.cursor()
    cursor.execute("DELETE FROM books WHERE book_id=%s", (book_id,))
    con.commit()
    deleted = cursor.rowcount > 0
    con.close()
    return deleted

def get_all_users_admin():
    con = get_connection()
    cursor = con.cursor(dictionary=True)
    cursor.execute("""
        SELECT u.user_id, u.username, d.full_name, d.gmail, d.phone 
        FROM users u 
        LEFT JOIN user_details d ON u.user_id = d.user_id
    """)
    users = cursor.fetchall()
    con.close()
    return users

def get_all_orders_admin():
    con = get_connection()
    cursor = con.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders ORDER BY order_date DESC")
    orders = cursor.fetchall()
    con.close()
    return orders

