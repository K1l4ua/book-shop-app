from flask import Flask, render_template, request, redirect, url_for, session, flash
import database as db

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Should be secure in prod

# Initialize DB
db.init_db()

@app.route('/')
def index():
    query = request.args.get('q')
    if query:
        books = db.search_books(query)
    else:
        books = db.get_all_books()
    return render_template('index.html', books=books)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = db.verify_user(username, password)
        if user:
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid credentials', 'error')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        details = {
            'full_name': request.form['full_name'],
            'address': request.form['address'],
            'city': request.form['city'],
            'state': request.form['state'],
            'country': request.form['country'],
            'phone': request.form['phone'],
            'gmail': request.form['gmail'],
            'pincode': request.form.get('pincode', '')
        }
        success, msg = db.create_user(username, password, details)
        if success:
            flash(msg, 'success')
            return redirect(url_for('login'))
        else:
            flash(msg, 'error')
    return render_template('login.html', register=True)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/add_to_cart/<int:book_id>', methods=['POST'])
def add_to_cart(book_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    quantity = int(request.form.get('quantity', 1))
    success, msg = db.add_to_cart_db(session['user_id'], book_id, quantity)
    if success:
        flash(msg, 'success')
    else:
        flash(msg, 'error')
    return redirect(url_for('index'))

@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    items = db.get_user_cart(session['user_id'])
    total = sum(item['subtotal'] for item in items)
    return render_template('cart.html', items=items, total=total)

@app.route('/remove_from_cart/<int:cart_id>')
def remove_from_cart(cart_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db.remove_from_cart_db(cart_id, session['user_id'])
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['POST'])
def checkout():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Recalculate total for security
    items = db.get_user_cart(session['user_id'])
    total = sum(item['subtotal'] for item in items)
    
    success, msg_or_id = db.process_checkout(session['user_id'], total)
    if success:
        return render_template('success.html', order_id=msg_or_id)
    else:
        flash(f"Checkout failed: {msg_or_id}", 'error')
        return redirect(url_for('cart'))

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == 'admin' and password == 'admin123':
            session['admin_logged_in'] = True
            flash('Admin login successful', 'success')
            return redirect(url_for('admin'))
        else:
            flash('Invalid admin credentials', 'error')
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('index'))

@app.route('/admin')
def admin():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
        
    books = db.get_all_books()
    orders = db.get_all_orders_admin()
    return render_template('admin.html', books=books, orders=orders)

@app.route('/admin/add_book', methods=['POST'])
def add_book():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
        
    try:
        book_id = int(request.form['book_id'])
        title = request.form['title']
        author = request.form['author']
        copies = int(request.form['copies'])
        price = float(request.form['price'])
        
        success, msg = db.add_new_book(book_id, title, author, copies, price)
        if success:
            flash(msg, 'success')
        else:
            flash(msg, 'error')
    except Exception as e:
        flash(str(e), 'error')
    return redirect(url_for('admin'))

@app.route('/admin/delete_book/<int:book_id>')
def delete_book(book_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
        
    if db.delete_book_db(book_id):
        flash("Book deleted", 'success')
    else:
        flash("Book not found", 'error')
    return redirect(url_for('admin'))

if __name__ == '__main__':
    app.run(debug=True)
