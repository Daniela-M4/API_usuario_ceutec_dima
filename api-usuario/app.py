from flask import Flask, jsonify, request
import hashlib
from flask_cors import CORS
from conexion import ConexionDB  

app = Flask(__name__)
CORS(app, resources={
    r"/*": {
        "origins": ["http://localhost:5500", "http://127.0.0.1:5500"],
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'dima049704'
app.config['MYSQL_DB'] = 'ventas'

db = ConexionDB(
    app.config['MYSQL_HOST'],
    app.config['MYSQL_USER'],
    app.config['MYSQL_PASSWORD'],
    app.config['MYSQL_DB']
)

@app.route('/')
def index():
    return 'Hola Mundo'

@app.route('/usuario', methods=['GET'])
def listar_usuarios():
    try:
        cursor = db.obtener_cursor()
        cursor.execute("SELECT idemp, usuario, clave, estado FROM usuario")
        datos = cursor.fetchall()
        usuarios = [{'idemp': row[0], 'usuario': row[1], 'clave': row[2], 'estado': row[3]} for row in datos]
        cursor.close()
        return jsonify({
            'usuarios': usuarios,
            'mensaje': 'Lista de usuarios obtenida exitosamente',
            'exito': True
        })
    except Exception as ex:
        return jsonify({"mensaje": f"Error: {str(ex)}", "exito": False}), 500

@app.route('/usuario/<int:id>', methods=['GET'])
def listar_usuario_por_id(id):
    try:
        usuario = leer_usuario_bd_by_id(id)
        if usuario:
            return jsonify(usuario)
        else:
            return jsonify({'mensaje': "Usuario no encontrado", 'exito': False}), 404
    except Exception as ex:
        return jsonify({'mensaje': "Error al obtener el usuario", 'exito': False}), 500

def leer_usuario_bd_by_id(id):
    try:
        cursor = db.obtener_cursor()
        cursor.execute("SELECT idemp, usuario, clave, estado FROM usuario WHERE idemp = %s", (id,))
        datos = cursor.fetchone()
        if datos is not None:
            usuario = {'idemp': datos[0], 'usuario': datos[1], 'clave': datos[2], 'estado': datos[3]}
            return usuario
        else:
            return None
    except Exception as ex:
        raise ex

@app.route('/usuario', methods=['POST'])
def registrar_usuario():
    if request.json.get('idemp') and request.json.get('usuario') and request.json.get('clave') and request.json.get('estado') is not None:
        try:
            usuario = leer_usuario_bd_by_id(request.json['idemp'])
            if usuario is not None:
                return jsonify({'mensaje': "Código ya existe, no se puede duplicar.", 'exito': False})
            else:
                cursor = db.obtener_cursor()
                sql = """INSERT INTO usuario (idemp, usuario, clave, estado) 
                        VALUES ('{0}', '{1}', '{2}', '{3}')""".format(
                            request.json['idemp'], 
                            request.json['usuario'],
                            hashlib.sha1(request.json['clave'].encode('utf-8')).hexdigest(), 
                            request.json['estado']
                        )
                cursor.execute(sql)
                db.conexion.commit()
                cursor.close()
                return jsonify({'mensaje': "Usuario registrado.", 'exito': True})
        except Exception as ex:
            print(f"Error al registrar usuario: {ex}")
            return jsonify({'mensaje': 'error', 'exito': False}), 500
    else:
        return jsonify({'mensaje': "Parámetros inválidos...", 'exito': False}), 400

@app.route('/usuario/<int:id>', methods=['PUT'])
def actualizar_usuario(id):
    if request.json.get('usuario') and request.json.get('clave') and request.json.get('estado') is not None:
        try:
            usuario = leer_usuario_bd_by_id(id)
            if usuario is not None:
                cursor = db.obtener_cursor()
                sql = """UPDATE usuario SET usuario = '{0}', clave = '{1}' , estado = '{2}' 
                        WHERE idemp = '{3}'""".format(
                            request.json['usuario'], 
                            hashlib.sha1(request.json['clave'].encode('utf-8')).hexdigest(), 
                            request.json['estado'], 
                            id
                        )
                cursor.execute(sql)
                db.conexion.commit()
                cursor.close()
                return jsonify({'mensaje': "Usuario actualizado.", 'exito': True})
            else:
                return jsonify({'mensaje': "Usuario no encontrado.", 'exito': False}), 404
        except Exception as ex:
            return jsonify({'mensaje': "Error", 'exito': False}), 500
    else: 
        return jsonify({'mensaje': "Parámetros inválidos...", 'exito': False}), 400

@app.route('/usuario/<int:id>', methods=['DELETE'])
def eliminar_usuario(id):
    try:
        usuario = leer_usuario_bd_by_id(id)
        if usuario is not None:
            cursor = db.obtener_cursor()
            sql = "DELETE FROM usuario WHERE idemp = '{0}'".format(id)
            cursor.execute(sql)
            db.conexion.commit()
            cursor.close()
            return jsonify({'mensaje': "Usuario eliminado.", 'exito': True})
        else:
            return jsonify({'mensaje': "Usuario no encontrado.", 'exito': False}), 404
    except Exception as ex:
        return jsonify({'mensaje': "Error", 'exito': False}), 500

@app.route('/usuario/login', methods=['POST'])
def autenticar_usuario():
    if request.json.get('usuario') and request.json.get('password'):
        try:
            cursor = db.obtener_cursor()
            sql = "SELECT idemp, usuario, clave FROM usuario WHERE usuario = '{0}'".format(request.json['usuario'])
            cursor.execute(sql)
            datos = cursor.fetchone()
            cursor.close()
            
            if datos is None:
                return jsonify({'mensaje': 'Usuario no encontrado', 'exito': False}), 404

            clave_hash = hashlib.sha1(request.json['password'].encode('utf-8')).hexdigest()
            if clave_hash == datos[2]:
                return jsonify({
                    'mensaje': 'Login exitoso',
                    'exito': True,
                    'usuario': {
                        'idemp': datos[0],
                        'usuario': datos[1],
                    }
                })
            else:
                return jsonify({'mensaje': 'Contraseña incorrecta', 'exito': False}), 401
            
        except Exception as ex:
            return jsonify({'mensaje': str(ex), 'exito': False}), 500
    else:
        return jsonify({'mensaje': "Parámetros inválidos...", 'exito': False}), 400

if __name__ == '__main__':
    app.run(debug=True)