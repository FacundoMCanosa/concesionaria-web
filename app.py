# itinerario_miercoles_molina_calderon/app.py

import sqlite3
import click
from flask import Flask, render_template, request, redirect, url_for, flash
from flask.cli import with_appcontext

# --- Configuración de la Aplicación Flask ---
app = Flask(__name__)
app.secret_key = 'molina_y_calderon_secret_key'

DATABASE = 'concesionaria.db'


# --- Lógica y Comandos de la Base de Datos ---

def get_db_connection():
    """Establece una conexión con la base de datos y la configura para devolver filas como diccionarios."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # Esto permite acceder a las columnas por su nombre
    return conn

def init_db():
    """Crea la tabla de autos si no existe."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS autos (
            chasis TEXT PRIMARY KEY,
            marca_modelo TEXT NOT NULL,
            version_anio_color_motor TEXT,
            kilometraje INTEGER NOT NULL,
            precio_venta REAL NOT NULL,
            segmento TEXT,
            condicion TEXT,
            flujo_venta TEXT DEFAULT 'Disponible'
        )
    ''')
    conn.commit()
    conn.close()

@click.command('init-db')
@with_appcontext
def init_db_command():
    """Comando de terminal para crear la base de datos. Se ejecuta con 'flask init-db'."""
    init_db()
    click.echo('Base de datos inicializada correctamente.')

# Agrega el comando a la aplicación Flask
app.cli.add_command(init_db_command)


# --- Rutas para las Páginas Públicas del Sitio Web ---

@app.route('/')
def inicio():
    """Ruta para la página de inicio."""
    return render_template('index.html')

@app.route('/vehiculos')
def vehiculos():
    """Ruta para la página de vehículos (antes productos)."""
    return render_template('vehiculos.html')

@app.route('/formulario')
def formulario():
    """Ruta para la página del formulario de contacto."""
    return render_template('formulario.html')


# --- Rutas de la Aplicación de Gestión de Inventario (CRUD) ---

@app.route('/inventario')
def inventario_index():
    """(Read) Muestra la lista de vehículos del inventario, con opción de búsqueda."""
    query = request.args.get('query', '')
    conn = get_db_connection()
    
    if query:
        search_term = '%' + query + '%'
        autos = conn.execute(
            'SELECT * FROM autos WHERE flujo_venta != "Vendido" AND '
            '(LOWER(marca_modelo) LIKE LOWER(?) OR LOWER(segmento) LIKE LOWER(?) OR LOWER(condicion) LIKE LOWER(?))',
            (search_term, search_term, search_term)
        ).fetchall()
    else:
        autos = conn.execute('SELECT * FROM autos WHERE flujo_venta != "Vendido" ORDER BY marca_modelo').fetchall()
    
    conn.close()
    return render_template('index_app.html', autos=autos, query=query)

@app.route('/inventario/agregar', methods=['GET', 'POST'])
def agregar():
    """(Create) Muestra el formulario para agregar un vehículo y procesa el envío."""
    if request.method == 'POST':
        # Recolectar y limpiar datos del formulario
        chasis = request.form['chasis'].strip()
        marca_modelo = request.form['marca_modelo'].strip()
        version_anio_color_motor = request.form['version_anio_color_motor'].strip()
        kilometraje = request.form['kilometraje']
        precio_venta = request.form['precio_venta']
        segmento = request.form['segmento']
        condicion = request.form['condicion']

        # Validación de campos obligatorios
        if not all([chasis, marca_modelo, kilometraje, precio_venta]):
            flash('Chasis, Marca/Modelo, Kilometraje y Precio son campos requeridos.', 'danger')
            return render_template('agregar.html', auto=request.form)

        conn = get_db_connection()
        try:
            conn.execute(
                'INSERT INTO autos (chasis, marca_modelo, version_anio_color_motor, kilometraje, precio_venta, segmento, condicion) VALUES (?, ?, ?, ?, ?, ?, ?)',
                (chasis, marca_modelo, version_anio_color_motor, int(kilometraje), float(precio_venta), segmento, condicion)
            )
            conn.commit()
            flash('¡Vehículo agregado exitosamente!', 'success')
        except sqlite3.IntegrityError:
            flash(f'Error: El número de chasis "{chasis}" ya existe. Ingrese un chasis único.', 'danger')
            return render_template('agregar.html', auto=request.form)
        except (ValueError, TypeError):
             flash('Error: Kilometraje y Precio deben ser números válidos.', 'danger')
             return render_template('agregar.html', auto=request.form)
        finally:
            conn.close()
        
        return redirect(url_for('inventario_index'))
    
    # Para el método GET, se pasa un diccionario vacío para que el template no falle
    return render_template('agregar.html', auto={})

@app.route('/inventario/editar/<chasis>', methods=['GET', 'POST'])
def editar(chasis):
    """(Update) Muestra el formulario para editar un vehículo y procesa el envío."""
    conn = get_db_connection()
    auto = conn.execute('SELECT * FROM autos WHERE chasis = ?', (chasis,)).fetchone()

    # Si se intenta editar un chasis que no existe, redirigir
    if auto is None:
        flash(f'Error: No se encontró el vehículo con chasis {chasis}.', 'danger')
        conn.close()
        return redirect(url_for('inventario_index'))

    if request.method == 'POST':
        marca_modelo = request.form['marca_modelo'].strip()
        version_anio_color_motor = request.form['version_anio_color_motor'].strip()
        kilometraje = request.form['kilometraje']
        precio_venta = request.form['precio_venta']
        segmento = request.form['segmento']
        condicion = request.form['condicion']
        flujo_venta = request.form['flujo_venta']

        if not all([marca_modelo, kilometraje, precio_venta]):
            flash('Marca/Modelo, Kilometraje y Precio son campos requeridos.', 'danger')
            return render_template('editar.html', auto=auto)
        
        try:
            conn.execute(
                'UPDATE autos SET marca_modelo = ?, version_anio_color_motor = ?, kilometraje = ?, precio_venta = ?, segmento = ?, condicion = ?, flujo_venta = ? WHERE chasis = ?',
                (marca_modelo, version_anio_color_motor, int(kilometraje), float(precio_venta), segmento, condicion, flujo_venta, chasis)
            )
            conn.commit()
            flash('¡Vehículo actualizado exitosamente!', 'success')
        except (ValueError, TypeError):
             flash('Error: Kilometraje y Precio deben ser números válidos.', 'danger')
             return render_template('editar.html', auto=auto)
        finally:
            conn.close()

        return redirect(url_for('inventario_index'))

    # Para el método GET, mostrar el formulario con los datos actuales del auto
    conn.close()
    return render_template('editar.html', auto=auto)

@app.route('/inventario/vender/<chasis>')
def vender(chasis):
    """(Update) Marca un vehículo como 'Vendido'."""
    conn = get_db_connection()
    conn.execute('UPDATE autos SET flujo_venta = "Vendido" WHERE chasis = ?', (chasis,))
    conn.commit()
    conn.close()
    flash(f'¡Venta del vehículo {chasis} registrada exitosamente!', 'success')
    return redirect(url_for('inventario_index'))

@app.route('/inventario/eliminar/<chasis>')
def eliminar(chasis):
    """(Delete) Elimina un vehículo de la base de datos."""
    conn = get_db_connection()
    conn.execute('DELETE FROM autos WHERE chasis = ?', (chasis,))
    conn.commit()
    conn.close()
    flash('¡Registro de vehículo eliminado permanentemente!', 'warning')
    return redirect(url_for('inventario_index'))


if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(debug=True)