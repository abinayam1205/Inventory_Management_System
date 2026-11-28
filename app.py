import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, session
import mysql.connector

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

# -------- DATABASE CONNECTION --------
def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "inventory_db")
    )

# -------- LOGIN --------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username == "admin" and password == "1234":
            session['user'] = username
            return redirect('/dashboard')
        else:
            return "Invalid credentials"

    return render_template('login.html')
# -------- PROFILE --------
@app.route('/profile')
def profile():
    return render_template('profile.html')

# -------- LOGOUT --------
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')

# -------- DASHBOARD --------
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
      return redirect('/login')
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) FROM products")
    total_products = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(quantity) FROM products")
    total_quantity = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(quantity * price) FROM products")
    total_value = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COUNT(*) FROM suppliers")
    total_suppliers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM customers")
    total_customers = cursor.fetchone()[0]

    conn.close()
    return render_template(
    'dashboard.html',
    total_products=total_products,
    total_quantity=total_quantity,
    total_value=total_value,
    total_suppliers=total_suppliers,
    total_customers=total_customers,
    products=products   # 🔥 important
)

    
# -------- PRODUCTS PAGE --------
@app.route('/', methods=['GET'])
def home():
    if 'user' not in session:
           return redirect('/login')
    conn = get_db()
    cursor = conn.cursor()

    search = request.args.get('search')
    category = request.args.get('category')

    query = "SELECT * FROM products WHERE 1=1"
    values = []

    if search:
        query += " AND name LIKE %s"
        values.append('%' + search + '%')

    if category:
        query += " AND category=%s"
        values.append(category)

    cursor.execute(query, tuple(values))
    products = cursor.fetchall()

    # ✅ FIXED (missing before)
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()

    cursor.execute("SELECT * FROM suppliers")
    suppliers = cursor.fetchall()

    conn.close()

    return render_template('index.html',
                           products=products,
                           categories=categories,
                           suppliers=suppliers)

# -------- ADD PRODUCT --------
@app.route('/add_product', methods=['POST'])
def add_product():
    conn = get_db()
    cursor = conn.cursor()

    name = request.form['name']
    category = request.form['category']
    supplier = request.form['supplier']
    qty = request.form['qty']
    price = request.form['price']

    cursor.execute(
        "INSERT INTO products(name, category, supplier, quantity, price) VALUES(%s,%s,%s,%s,%s)",
        (name, category, supplier, qty, price)
    )

    conn.commit()
    conn.close()

    return redirect('/')

# -------- DELETE PRODUCT --------
@app.route('/delete/<int:id>')
def delete(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id=%s", (id,))
    conn.commit()
    conn.close()
    return redirect('/')

# -------- EDIT PRODUCT --------
@app.route('/edit/<int:id>', methods=['GET','POST'])
def edit_product(id):
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        qty = request.form['qty']
        price = request.form['price']
        category = request.form['category']
        supplier = request.form['supplier']

        cursor.execute(
            "UPDATE products SET name=%s,category=%s, supplier=%s,quantity=%s, price=%s WHERE id=%s",
            (name, category, supplier, qty, price, id)
        )
        conn.commit()
        conn.close()
        return redirect('/')

    cursor.execute("SELECT * FROM products WHERE id=%s", (id,))
    product = cursor.fetchone()
    conn.close()

    return render_template('edit_product.html', product=product)

# -------- CATEGORIES --------
# -------- CATEGORIES --------
@app.route('/categories', methods=['GET','POST'])
def categories():

    conn = get_db()
    cursor = conn.cursor()

    # ADD CATEGORY
    if request.method == 'POST':

        name = request.form['name']

        cursor.execute(
            "INSERT INTO categories(name) VALUES(%s)",
            (name,)
        )

        conn.commit()

    # SEARCH
    search = request.args.get('search')

    query = """
        SELECT 
            c.id,
            c.name,
            COUNT(p.id),
            COALESCE(SUM(p.quantity),0),
            COALESCE(SUM(p.quantity * p.price),0)
        FROM categories c
        LEFT JOIN products p 
        ON c.name = p.category
    """

    values = []

    # APPLY SEARCH
    if search:
        query += " WHERE c.name LIKE %s"
        values.append('%' + search + '%')

    query += " GROUP BY c.id, c.name"

    cursor.execute(query, tuple(values))

    data = cursor.fetchall()

    conn.close()

    return render_template(
        'categories.html',
        categories=data
    )


# -------- DELETE CATEGORY --------
@app.route('/delete_category/<int:id>')
def delete_category(id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM categories WHERE id=%s",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect('/categories')


# -------- EDIT CATEGORY --------
@app.route('/edit_category/<int:id>', methods=['GET','POST'])
def edit_category(id):

    conn = get_db()
    cursor = conn.cursor()

    # UPDATE CATEGORY
    if request.method == 'POST':

        name = request.form['name']

        cursor.execute(
            "UPDATE categories SET name=%s WHERE id=%s",
            (name, id)
        )

        conn.commit()
        conn.close()

        return redirect('/categories')

    # FETCH CATEGORY
    cursor.execute(
        "SELECT * FROM categories WHERE id=%s",
        (id,)
    )

    category = cursor.fetchone()

    conn.close()

    return render_template(
        'edit_category.html',
        category=category
    )

# -------- SUPPLIERS --------
@app.route('/suppliers', methods=['GET','POST'])
def suppliers():

    conn = get_db()
    cursor = conn.cursor()

    # ADD SUPPLIER
    if request.method == 'POST':

        name = request.form['name']
        contact = request.form['contact']
        address = request.form['address']

        cursor.execute(
            "INSERT INTO suppliers(name, contact, address) VALUES(%s,%s,%s)",
            (name, contact, address)
        )

        conn.commit()

        return redirect('/suppliers')

    # SEARCH
    search = request.args.get('search')

    if search:

        cursor.execute(
            "SELECT * FROM suppliers WHERE name LIKE %s",
            ('%' + search + '%',)
        )

    else:

        cursor.execute("SELECT * FROM suppliers")

    data = cursor.fetchall()

    conn.close()

    return render_template(
        'suppliers.html',
        suppliers=data
    )# -------- DELETE SUPPLIER --------
@app.route('/delete_supplier/<int:id>')
def delete_supplier(id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM suppliers WHERE id=%s", (id,))
    conn.commit()
    conn.close()

    return redirect('/suppliers')
# -------- EDIT SUPPLIER --------
@app.route('/edit_supplier/<int:id>', methods=['GET','POST'])
def edit_supplier(id):
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        contact = request.form['contact']
        address = request.form['address']

        cursor.execute(
            "UPDATE suppliers SET name=%s, contact=%s, address=%s WHERE id=%s",
            (name, contact, address, id)
        )
        conn.commit()
        conn.close()
        return redirect('/suppliers')

    cursor.execute("SELECT * FROM suppliers WHERE id=%s", (id,))
    data = cursor.fetchone()
    conn.close()

    return render_template('edit_supplier.html', supplier=data)


# -------- CUSTOMERS --------
@app.route('/customers', methods=['GET', 'POST'])
def customers():
    conn = get_db()
    cursor = conn.cursor()

    # ADD CUSTOMER
    if request.method == 'POST':
        name = request.form['name']
        contact = request.form['contact']
        address = request.form['address']

        cursor.execute(
            "INSERT INTO customers(name, contact, address) VALUES(%s,%s,%s)",
            (name, contact, address)
        )
        conn.commit()
        return redirect('/customers')
    # SEARCH
    search = request.args.get('search')

    if search:

        cursor.execute(
            "SELECT * FROM customers WHERE name LIKE %s",
            ('%' + search + '%',)
        )

    else:

        cursor.execute("SELECT * FROM customers")

    data = cursor.fetchall()

    conn.close()

    return render_template(
        'customers.html',
        customers=data
    )

    # GET CUSTOMERS ONLY (FIXED)
    cursor.execute("SELECT * FROM customers")
    data = cursor.fetchall()

    conn.close()
    return render_template('customers.html', customers=data)


# DELETE CUSTOMER
@app.route('/delete_customer/<int:id>')
def delete_customer(id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM customers WHERE id=%s", (id,))
    conn.commit()
    conn.close()

    return redirect('/customers')


# EDIT CUSTOMER
@app.route('/edit_customer/<int:id>', methods=['GET', 'POST'])
def edit_customer(id):
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        contact = request.form['contact']
        address = request.form['address']

        cursor.execute(
            "UPDATE customers SET name=%s, contact=%s, address=%s WHERE id=%s",
            (name, contact, address, id)
        )

        conn.commit()
        conn.close()
        return redirect('/customers')

    cursor.execute("SELECT * FROM customers WHERE id=%s", (id,))
    customer = cursor.fetchone()

    conn.close()
    return render_template('edit_customer.html', customer=customer)
# -------- ORDERS --------
@app.route('/orders', methods=['GET','POST'])
def orders():
    conn = get_db()
    cursor = conn.cursor()

    # ADD ORDER
    if request.method == 'POST':
        customer = request.form['customer']
        product = request.form['product']
        qty = int(request.form['quantity'])

        # GET PRICE
        cursor.execute("SELECT price, quantity FROM products WHERE name=%s", (product,))
        result = cursor.fetchone()

        if result:
            price = result[0]
            stock = result[1]

            if stock >= qty:
                total = price * qty

                # INSERT ORDER
                cursor.execute(
                    "INSERT INTO orders(customer, product, quantity, total_amount) VALUES(%s,%s,%s,%s)",
                    (customer, product, qty, total)
                )

                # UPDATE STOCK
                cursor.execute(
                    "UPDATE products SET quantity = quantity - %s WHERE name=%s",
                    (qty, product)
                )

                conn.commit()
            else:
                return "Not enough stock!"

        return redirect('/orders')

    # FETCH DATA
    cursor.execute("SELECT * FROM orders ORDER BY id DESC")
    orders = cursor.fetchall()

    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    cursor.execute("SELECT * FROM customers")
    customers = cursor.fetchall()

    conn.close()

    return render_template('orders.html',
                           orders=orders,
                           products=products,
                           customers=customers)

# -------- RUN --------
if __name__ == '__main__':
    app.run(debug=True)