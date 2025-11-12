from flask import Flask, request, redirect, url_for, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "clave_secreta"

# --- Funciones de base de datos ---
def conectar():
    return sqlite3.connect("tienda.db", check_same_thread=False)

def crear_tablas():
    con = conectar()
    cur = con.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT UNIQUE,
            contrasena TEXT
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            marca TEXT,
            modelo TEXT,
            precio REAL,
            disponible INTEGER
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS carrito (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT,
            producto_id INTEGER,
            FOREIGN KEY (producto_id) REFERENCES productos(id)
        )
    ''')

    cur.execute("SELECT COUNT(*) FROM productos")
    if cur.fetchone()[0] == 0:
        productos = [
            ("Apple", "iPhone 15 Pro Max", 34999, 1),
            ("Samsung", "Galaxy S24 Ultra", 32999, 1),
            ("Xiaomi", "13 Ultra", 25999, 1),
            ("OnePlus", "11 5G", 21999, 1),
            ("Google", "Pixel 8 Pro", 29999, 1),
            ("Asus", "ROG Phone 8", 31999, 1),
            ("Honor", "Magic6 Pro", 27999, 1),
            ("Motorola", "Edge 50 Ultra", 24999, 1),
            ("Sony", "Xperia 1 V", 28999, 1),
            ("Huawei", "Mate 60 Pro", 30999, 1)
        ]
        cur.executemany("INSERT INTO productos (marca, modelo, precio, disponible) VALUES (?, ?, ?, ?)", productos)
    con.commit()
    con.close()

crear_tablas()

# --- Rutas principales ---
@app.route('/')
def index():
    con = conectar()
    cur = con.cursor()
    cur.execute("SELECT * FROM productos WHERE disponible=1")
    productos = cur.fetchall()
    con.close()

    html = """
    <html>
    <head>
        <title>Tienda de Teléfonos</title>
        <style>
            body { font-family: Arial; background:#f5f5f5; text-align:center; }
            h1 { color:#007bff; }
            .producto {
                display:inline-block;
                border:1px solid #ccc;
                border-radius:10px;
                background:white;
                padding:10px;
                margin:10px;
                width:250px;
                box-shadow:2px 2px 8px rgba(0,0,0,0.1);
            }
            a { text-decoration:none; color:white; background:#007bff; padding:5px 10px; border-radius:5px; }
            a:hover { background:#0056b3; }
            .topnav { background:#007bff; color:white; padding:10px; }
            .topnav a { color:white; margin:0 10px; }
        </style>
    </head>
    <body>
        <div class="topnav">
            <a href="/">Inicio</a>
            <a href="/carrito">Carrito</a>
            <a href="/login">Iniciar sesión</a>
            <a href="/register">Registrarse</a>
        </div>
        <h1>📱 Tienda de Teléfonos</h1>
    """
    for p in productos:
        html += f"""
        <div class='producto'>
            <h3>{p[1]} {p[2]}</h3>
            <p>Precio: ${p[3]:,.2f}</p>
            <a href='/agregar/{p[0]}'>Agregar al carrito</a>
        </div>
        """
    html += "</body></html>"
    return html

@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form['usuario']
        contrasena = request.form['contrasena']
        con = conectar()
        cur = con.cursor()
        cur.execute("SELECT * FROM usuarios WHERE usuario=? AND contrasena=?", (usuario, contrasena))
        user = cur.fetchone()
        con.close()
        if user:
            session['usuario'] = usuario
            return redirect(url_for('index'))
        else:
            return "<h3>Usuario o contraseña incorrectos. <a href='/login'>Intentar de nuevo</a></h3>"

    return """
    <h2>Iniciar Sesión</h2>
    <form method="POST">
        Usuario: <input type="text" name="usuario"><br><br>
        Contraseña: <input type="password" name="contrasena"><br><br>
        <input type="submit" value="Ingresar">
    </form>
    <a href='/register'>Crear cuenta nueva</a>
    """

@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == "POST":
        usuario = request.form['usuario']
        contrasena = request.form['contrasena']
        try:
            con = conectar()
            cur = con.cursor()
            cur.execute("INSERT INTO usuarios (usuario, contrasena) VALUES (?, ?)", (usuario, contrasena))
            con.commit()
            con.close()
            return "<h3>Usuario registrado correctamente. <a href='/login'>Iniciar sesión</a></h3>"
        except sqlite3.IntegrityError:
            return "<h3>El usuario ya existe. <a href='/register'>Intentar de nuevo</a></h3>"

    return """
    <h2>Registro de Usuario</h2>
    <form method="POST">
        Usuario: <input type="text" name="usuario"><br><br>
        Contraseña: <input type="password" name="contrasena"><br><br>
        <input type="submit" value="Registrar">
    </form>
    <a href='/login'>Volver al login</a>
    """

@app.route('/carrito')
def carrito():
    if 'usuario' not in session:
        return redirect(url_for('login'))
    con = conectar()
    cur = con.cursor()
    cur.execute("""
        SELECT carrito.id, productos.marca, productos.modelo, productos.precio
        FROM carrito
        JOIN productos ON carrito.producto_id = productos.id
        WHERE carrito.usuario=?
    """, (session['usuario'],))
    items = cur.fetchall()
    con.close()

    total = sum([i[3] for i in items])
    iva = total * 0.16
    envio = 200 if total > 0 else 0
    total_final = total + iva + envio

    html = f"""
    <h2>🛒 Carrito de {session['usuario']}</h2>
    <table border='1' style='margin:auto;'>
    <tr><th>Marca</th><th>Modelo</th><th>Precio</th><th>Eliminar</th></tr>
    """
    for i in items:
        html += f"<tr><td>{i[1]}</td><td>{i[2]}</td><td>${i[3]:,.2f}</td><td><a href='/eliminar/{i[0]}'>X</a></td></tr>"
    html += f"""
    </table>
    <h3>Total: ${total:,.2f}</h3>
    <h4>IVA (16%): ${iva:,.2f}</h4>
    <h4>Envío: ${envio:,.2f}</h4>
    <h2>Total Final: ${total_final:,.2f}</h2>
    <a href='/pagar'>Pagar ahora</a> | <a href='/'>Seguir comprando</a>
    """
    return html

@app.route('/agregar/<int:producto_id>')
def agregar(producto_id):
    if 'usuario' not in session:
        return redirect(url_for('login'))
    con = conectar()
    cur = con.cursor()
    cur.execute("INSERT INTO carrito (usuario, producto_id) VALUES (?, ?)", (session['usuario'], producto_id))
    con.commit()
    con.close()
    return "<h3>Producto agregado al carrito. <a href='/'>Volver</a></h3>"

@app.route('/eliminar/<int:id>')
def eliminar(id):
    con = conectar()
    cur = con.cursor()
    cur.execute("DELETE FROM carrito WHERE id=?", (id,))
    con.commit()
    con.close()
    return "<h3>Producto eliminado del carrito. <a href='/carrito'>Volver al carrito</a></h3>"

@app.route('/pagar')
def pagar():
    if 'usuario' not in session:
        return redirect(url_for('login'))
    con = conectar()
    cur = con.cursor()
    cur.execute("DELETE FROM carrito WHERE usuario=?", (session['usuario'],))
    con.commit()
    con.close()
    return "<h3>✅ Pago realizado con éxito. ¡Gracias por su compra! <a href='/'>Volver a la tienda</a></h3>"

@app.route('/logout')
def logout():
    session.clear()
    return "<h3>Sesión cerrada correctamente. <a href='/'>Volver</a></h3>"

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)