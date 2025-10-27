import sqlite3
import datetime
import os
from tabulate import tabulate

DB_NAME = "coworking.db"

def inicializar_db():
    db_existe = os.path.exists(DB_NAME)
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS Clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombres TEXT NOT NULL CHECK(nombres <> ''),
                apellidos TEXT NOT NULL CHECK(apellidos <> '')
            )
            """)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS Salas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL CHECK(nombre <> ''),
                cupo INTEGER NOT NULL CHECK(cupo > 0)
            )
            """)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS Reservaciones (
                folio INTEGER PRIMARY KEY AUTOINCREMENT,
                id_cliente INTEGER NOT NULL,
                id_sala INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                turno TEXT NOT NULL,
                evento TEXT NOT NULL CHECK(evento <> ''),
                FOREIGN KEY(id_cliente) REFERENCES Clientes(id),
                FOREIGN KEY(id_sala) REFERENCES Salas(id),
                UNIQUE(id_sala, fecha, turno)
            )
            """)
            conn.commit()
        if not db_existe:
            print(f"Se ha creado una nueva base de datos: '{DB_NAME}'.")
        else:
            print(f"Base de datos '{DB_NAME}' cargada correctamente.")
    except sqlite3.Error as e:
        print(f"Error al inicializar la base de datos SQLite: {e}")

def registrar_cliente():
    print("\n4. Registrar Nuevo Cliente ")
    nombres = ""
    while not nombres:
        nombres = input("Nombres del cliente: ").strip()
        if not nombres:
            print("El nombre no puede omitirse.")
    apellidos = ""
    while not apellidos:
        apellidos = input("Apellidos del cliente: ").strip()
        if not apellidos:
            print("Los apellidos no pueden omitirse.")
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO Clientes (nombres, apellidos) VALUES (?, ?)", (nombres, apellidos))
            nuevo_id = cursor.lastrowid
            conn.commit()
            print(f"\nCliente '{nombres} {apellidos}' registrado con éxito. Clave: {nuevo_id}")
    except sqlite3.Error as e:
        print(f"Error al registrar cliente: {e}")

def registrar_sala():
    print("\n5. Registrar Nueva Sala")
    nombre = ""
    while not nombre:
        nombre = input("Nombre de la sala: ").strip()
        if not nombre:
            print("El nombre no puede omitirse.")
    cupo = 0
    while cupo <= 0:
        try:
            cupo = int(input("Cupo de la sala: "))
            if cupo <= 0:
                print("El cupo debe ser mayor a 0.")
        except ValueError:
            print("Debe ingresar un número entero.")
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO Salas (nombre, cupo) VALUES (?, ?)", (nombre, cupo))
            nuevo_id = cursor.lastrowid
            conn.commit()
            print(f"\nSala '{nombre}' registrada con éxito. ID: {nuevo_id}")
    except sqlite3.Error as e:
        print(f"Error al registrar sala: {e}")

def registrar_reservacion():
    print("\n1. Registrar Reservación de Sala")
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT id, apellidos, nombres FROM Clientes ORDER BY apellidos, nombres")
            clientes = cursor.fetchall()
            if not clientes:
                print("No hay clientes registrados.")
                return
            print("\nClientes registrados:")
            for c in clientes:
                print(f"  {c[0]} - {c[1]}, {c[2]}")
            
            id_cliente = None
            while True:
                clave_txt = input("\nElige la clave del cliente (o 0 para cancelar): ")
                if clave_txt == '0':
                    return
                try:
                    id_cliente = int(clave_txt)
                    cursor.execute("SELECT * FROM Clientes WHERE id = ?", (id_cliente,))
                    if cursor.fetchone():
                        break
                    else:
                        print("No existe cliente con esa clave.")
                except ValueError:
                    print("Debe ingresar un número.")

            fecha_minima = datetime.date.today() + datetime.timedelta(days=2)
            print(f"\nLa fecha mínima para reservar es {fecha_minima.strftime('%d/%m/%Y')}")
            fecha_txt = input("Fecha (DD/MM/YYYY): ")
            fecha = datetime.datetime.strptime(fecha_txt, "%d/%m/%Y").date()
            if fecha < fecha_minima:
                print("Debe reservar con al menos 2 días de anticipación.")
                return

            cursor.execute("SELECT id, nombre, cupo FROM Salas")
            salas = cursor.fetchall()
            if not salas:
                print("No hay salas registradas.")
                return

            print("\nSalas disponibles y ocupadas en esa fecha:")
            for s in salas:
                cursor.execute("SELECT turno FROM Reservaciones WHERE id_sala=? AND fecha=?", (s[0], fecha_txt))
                ocupados = [row[0] for row in cursor.fetchall()]
                estado = f"Ocupados: {', '.join(ocupados)}" if ocupados else "Sin reservaciones aún"
                print(f"  {s[0]} - {s[1]} (Cupo {s[2]}) | {estado}")

            id_sala = int(input("\nElige el ID de la sala: "))
            turno = input("Turno (Matutino, Vespertino, Nocturno): ").strip().capitalize()
            if turno not in ("Matutino", "Vespertino", "Nocturno"):
                print("Turno no válido.")
                return
            cursor.execute("SELECT * FROM Reservaciones WHERE id_sala=? AND fecha=? AND turno=?",
                           (id_sala, fecha_txt, turno))
            if cursor.fetchone():
                print("Esa sala ya está ocupada en ese turno.")
                return

            evento = ""
            while not evento:
                evento = input("Nombre del evento: ").strip()
                if not evento:
                    print("El nombre no puede estar vacío.")

            cursor.execute("""
                INSERT INTO Reservaciones (id_cliente, id_sala, fecha, turno, evento)
                VALUES (?, ?, ?, ?, ?)
            """, (id_cliente, id_sala, fecha_txt, turno, evento))
            conn.commit()
            print("Reservación creada con éxito.")
    except Exception as e:
        print(f"Error al registrar reservación: {e}")

def consultar_reservaciones():
    print("\n3. Consultar Reservaciones por Fecha")
    try:
        fecha_txt = input("Fecha (DD/MM/YYYY): ").strip()
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT R.folio, R.fecha, R.turno, R.evento, 
                       C.nombres || ' ' || C.apellidos AS cliente,
                       S.nombre AS sala
                FROM Reservaciones R
                JOIN Clientes C ON R.id_cliente = C.id
                JOIN Salas S ON R.id_sala = S.id
                WHERE R.fecha = ?
                ORDER BY S.nombre, R.turno
            """, (fecha_txt,))
            filas = cursor.fetchall()
            if not filas:
                print("No hay reservaciones para esa fecha.")
                return
            headers = ["Folio", "Fecha", "Turno", "Evento", "Cliente", "Sala"]
            print(tabulate(filas, headers=headers, tablefmt="grid"))
    except Exception as e:
        print(f"Error al consultar reservaciones: {e}")

def editar_reservacion():
    print("\n2. Editar nombre del evento en rango de fechas")
    try:
        inicio_txt = input("Fecha inicial (DD/MM/YYYY): ")
        fin_txt = input("Fecha final (DD/MM/YYYY): ")
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT R.folio, R.fecha, R.evento, C.nombres || ' ' || C.apellidos, S.nombre
                FROM Reservaciones R
                JOIN Clientes C ON R.id_cliente = C.id
                JOIN Salas S ON R.id_sala = S.id
                WHERE date(substr(R.fecha,7,4)||'-'||substr(R.fecha,4,2)||'-'||substr(R.fecha,1,2))
                      BETWEEN date(substr(? ,7,4)||'-'||substr(? ,4,2)||'-'||substr(? ,1,2))
                          AND date(substr(? ,7,4)||'-'||substr(? ,4,2)||'-'||substr(? ,1,2))
            """, (inicio_txt, inicio_txt, inicio_txt, fin_txt, fin_txt, fin_txt))
            resultados = cursor.fetchall()
            if not resultados:
                print("No hay reservaciones en ese rango de fechas.")
                return
            headers = ["Folio", "Fecha", "Evento", "Cliente", "Sala"]
            print(tabulate(resultados, headers=headers, tablefmt="grid"))
            folio = int(input("Ingrese el folio del evento que desea editar: "))
            nuevo_evento = input("Nuevo nombre del evento: ").strip()
            if not nuevo_evento:
                print("El nombre no puede estar vacío.")
                return
            cursor.execute("UPDATE Reservaciones SET evento=? WHERE folio=?", (nuevo_evento, folio))
            conn.commit()
            print("Evento actualizado con éxito.")
    except Exception as e:
        print(f"Error al editar reservación: {e}")

def menu():
    inicializar_db()
    while True:
        print("\n================ MENU PRINCIPAL ================")
        print("1. Registrar una Reservación")
        print("2. Editar nombre de una Reservación")
        print("3. Consultar Reservaciones por Fecha")
        print("4. Registrar un Cliente")
        print("5. Registrar una Sala")
        print("6. Salir")
        print("================================================")
        opcion = input("Seleccione una opción (1-6): ").strip()
        if opcion == "1":
            registrar_reservacion()
        elif opcion == "2":
            editar_reservacion()
        elif opcion == "3":
            consultar_reservaciones()
        elif opcion == "4":
            registrar_cliente()
        elif opcion == "5":
            registrar_sala()
        elif opcion == "6":
            confirmar_salida = input("¿Desea salir? (s/n): ").upper()
            if confirmar_salida == "s":
                print("Gracias por usar el sistema.")
                break
        else:
            print("Opción inválida.")
        input("\n(Presione Enter para continuar...)")

if __name__ == "__main__":
    menu()
